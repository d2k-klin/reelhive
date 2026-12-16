"""Starts runs and drives the graphs. The CLI (and the M3 UI) are thin layers over this."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import shutil
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from reelhive.config import Config
from reelhive.core.context import RunCancelled, RunContext
from reelhive.core.events import Event, EventBus
from reelhive.graphs.draft import build_draft_graph
from reelhive.graphs.production import FINISHING, build_production_graph
from reelhive.graphs.production import NODES as PRODUCTION_NODES
from reelhive.levels import LEVELS
from reelhive.schemas.brief import Brief
from reelhive.schemas.publish import Platform, PostCopy, PostResult, PublishJob
from reelhive.schemas.scene_spec import SceneSpec, VisualAsset
from reelhive.schemas.script import Script

if TYPE_CHECKING:
    from strands.models.model import Model

    from reelhive.audio.tts.base import TTS


@dataclass
class RunResult:
    run_dir: Path
    status: str  # "done" | "stopped"
    video: Path | None = None
    report: list[str] = field(default_factory=list)


def snapshot_visual(run_dir: Path, visual: VisualAsset) -> VisualAsset | None:
    """Keep moved scenes safe when the resolver later writes to a numbered filename."""
    from reelhive.visuals.resolver import local_asset

    source = local_asset(run_dir, visual.file)
    if not source.is_file():
        return None
    if not source.name.startswith("scene_"):
        return visual
    with source.open("rb") as media:
        key = hashlib.file_digest(media, "sha256").hexdigest()
    name = Path("visuals/clips" if visual.media == "video" else "visuals") / f"board_{key}{source.suffix}"
    dest = local_asset(run_dir, str(name))
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    return visual.model_copy(update={"file": str(name)})


def push_version(run_dir: Path, key: str, content: str, suggestion: str | None = None) -> None:
    """Keep the previous version of a beat or scene before it changes, so the change can be undone."""
    folder = run_dir / "versions" / key
    folder.mkdir(parents=True, exist_ok=True)
    n = max((int(p.stem) for p in folder.glob("*.json")), default=0) + 1
    (folder / f"{n:04d}.json").write_text(json.dumps({"content": content, "suggestion": suggestion}))


def pop_version(run_dir: Path, key: str) -> tuple[str, str | None]:
    """The most recent saved version (removed from the stack), or ValueError when there is nothing to undo."""
    versions = sorted((run_dir / "versions" / key).glob("*.json"))
    if not versions:
        raise ValueError(f"nothing to undo for {key.replace('_', ' ')}")
    data = json.loads(versions[-1].read_text())
    versions[-1].unlink()
    return data["content"], data.get("suggestion")


def _slug(text: str) -> str:
    return "-".join(re.findall(r"[a-z0-9]+", text.lower())[:4]) or "run"


class Service:
    def __init__(
        self,
        config: Config,
        models: dict[str, Model] | None = None,
        tts: TTS | None = None,
        renderer: Callable[[Path, Path, Callable[[float], None]], None] | None = None,
        *,
        spec_only: bool = False,
        image_generator: Any = None,
        http: Any = None,
    ) -> None:
        self.config = config
        self._models = models
        self._tts = tts
        self._renderer = renderer
        self.spec_only = spec_only
        self.image_generator = image_generator
        self.http = http  # an httpx.Client for publishing; None makes a real one per platform

    def _dependencies(self, *, local: bool = False) -> None:
        if self._models is None and not local:
            from reelhive.providers.factory import build_models

            self._models = build_models(self.config)
        if self._tts is None:
            from reelhive.audio.tts.kokoro import KokoroTTS

            self._tts = KokoroTTS()
        if self._renderer is None:
            from reelhive.render.bridge import render

            self._renderer = render

    def new_run(self, brief: Brief, on_event: Callable[[Event], None] | None = None) -> RunContext:
        self._dependencies(local=bool(brief.recap))
        stamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S-%f")
        run_dir = self.config.runs_dir / f"{stamp}_{_slug(brief.storyline)}"
        run_dir.mkdir(parents=True, exist_ok=False)
        (run_dir / "config.json").write_text(self.config.model_dump_json(indent=2))
        return self._context(run_dir, brief, on_event)

    def _context(self, run_dir: Path, brief: Brief, on_event: Callable[[Event], None] | None) -> RunContext:
        assert self._tts is not None and self._renderer is not None
        events = EventBus(run_dir / "run.log.jsonl")
        if on_event:
            events.subscribe(on_event)
        return RunContext(
            run_dir=run_dir,
            brief=brief,
            events=events,
            models=self._models or {},
            tts=self._tts,
            renderer=self._renderer,
            config=self.config,
            spec_only=self.spec_only,
            image_generator=self.image_generator,
            http=self.http,
        )

    @staticmethod
    def _reopen_finishing(ctx: RunContext) -> None:
        """Edits invalidate every verdict and cut: check, render and review again from `critic`."""
        ctx.completed.difference_update(FINISHING)
        ctx.critic_passed = ctx.recheck_passed = ctx.story_reviewed = False
        ctx.visual_repairs.clear()
        ctx.review_passed, ctx.review_rounds, ctx.plan_rounds, ctx.story_rounds = None, 0, 0, 0

    @staticmethod
    def _status(ctx: RunContext, status: str, report: list[str] | None = None) -> None:
        temporary = ctx.path("status.tmp")
        data: dict[str, object] = {"status": status}
        if report:
            data["report"] = report
        temporary.write_text(json.dumps(data))
        temporary.replace(ctx.path("status.json"))

    async def run_async(self, ctx: RunContext, *, approved: bool = False) -> RunResult:
        state = {"ctx": ctx}
        task = f"Make a {ctx.brief.duration}s video for: {ctx.brief.audience}"
        try:
            if not approved and not ctx.brief.recap:
                self._status(ctx, "drafting")
                await build_draft_graph().invoke_async(task, state)
                if LEVELS[ctx.brief.level].approval_stops:
                    self._status(ctx, "awaiting_script")
                    ctx.events.emit("run.paused", status="awaiting_script", script=str(ctx.path("script.json")))
                    return RunResult(ctx.run_dir, "awaiting_script")
            self._status(ctx, "producing")
            stage = (
                "prepare"
                if ctx.brief.level == "high" and ctx.stage != "finish"
                else "finish"
                if ctx.stage == "finish"
                else "all"
            )
            ctx.stage = stage
            ctx.checkpoint()
            if ctx.brief.recap:
                from reelhive.graphs.recap import build_recap_graph

                graph = build_recap_graph()
            else:
                graph = build_production_graph(stage)
            result = await graph.invoke_async(task, state)
            if stage == "prepare":
                self._status(ctx, "awaiting_scenes")
                ctx.events.emit("run.paused", status="awaiting_scenes")
                return RunResult(ctx.run_dir, "awaiting_scenes")
        except RunCancelled:
            self._status(ctx, "cancelled")
            ctx.events.emit("run.cancelled", status="cancelled")
            return RunResult(ctx.run_dir, "cancelled")
        except Exception as e:
            report = [f"{type(e).__name__}: {e}"]
            self._status(ctx, "failed", report)
            ctx.events.emit("run.finished", status="failed", report=report)
            raise
        ran = {n.node_id for n in result.execution_order}
        for node in PRODUCTION_NODES:
            if node not in ran:
                ctx.events.emit("node.skipped", node=node)
        if ctx.video:
            from reelhive.audio.mixer import probe

            info = probe(ctx.video)
            ctx.events.emit(
                "run.finished",
                status="done",
                video=str(ctx.video),
                duration=info["duration"],
                size=ctx.video.stat().st_size,
            )
            self._status(ctx, "done")
            return RunResult(ctx.run_dir, "done", video=ctx.video)
        if ctx.spec_only and "render" in ran:
            ctx.events.emit("run.finished", status="done", spec=str(ctx.path("spec.json")))
            self._status(ctx, "done")
            return RunResult(ctx.run_dir, "done")
        ctx.events.emit("run.finished", status="stopped", report=ctx.failures)
        self._status(ctx, "stopped", ctx.failures)
        return RunResult(ctx.run_dir, "stopped", report=ctx.failures)

    def run(self, brief: Brief, on_event: Callable[[Event], None] | None = None) -> RunResult:
        return asyncio.run(self.run_async(self.new_run(brief, on_event)))

    def cut(self, parent: Path, brief: Brief, on_event: Callable[[Event], None] | None = None) -> RunResult:
        """A new run that cuts the parent's video for `brief` (see core/cut.py), reusing its research and script."""
        from reelhive.core.cut import seed

        ctx = self.new_run(brief, on_event)
        seed(parent.resolve(), ctx.run_dir)
        return asyncio.run(self.run_async(ctx))

    def approve(self, run_dir: Path, on_event: Callable[[Event], None] | None = None) -> RunResult:
        run_dir = run_dir.resolve()
        # Exclusive marker prevents two terminals from producing the same run concurrently.
        lock = run_dir / ".production.lock"
        try:
            with lock.open("x"):
                pass
        except FileExistsError as e:
            raise ValueError(f"run is already being produced; if no other process is, delete {lock}") from e
        try:
            if json.loads((run_dir / "status.json").read_text())["status"] != "awaiting_script":
                raise ValueError("run is not awaiting script approval")
            ctx = self.load(run_dir, on_event)
            ctx.script = Script.model_validate_json((run_dir / "script.json").read_text())
            script = ctx.script
            ctx.path("script.approved.json").write_text(script.model_dump_json(indent=2))
            ctx.events.emit("script.approved", beats=len(script.beats))
            return asyncio.run(self.run_async(ctx, approved=True))
        finally:
            lock.unlink()

    def suggest(
        self,
        run_dir: Path,
        kind: str,
        index: int,
        on_event: Callable[[Event], None] | None = None,
        fresh: bool = False,
    ) -> Any:
        """3-4 quick-action suggestions for one beat or scene of a run (M6). Read-only; cached per version."""
        from reelhive.agents.suggester import suggest
        from reelhive.providers.factory import ProviderError, build_model
        from reelhive.schemas.scene_spec import SceneSpec

        run_dir = run_dir.resolve()
        brief = Brief.model_validate(yaml.safe_load((run_dir / "brief.yaml").read_text()))
        script = Script.model_validate_json((run_dir / "script.json").read_text())
        spec_path = run_dir / "spec.json"
        spec = SceneSpec.model_validate_json(spec_path.read_text()) if spec_path.exists() else None
        if self._models and "fast" in self._models:
            model = self._models["fast"]
        elif self.config.provider == "copilot":
            # ponytail: first version runs on Strands providers (plan §3.10); Copilot is a follow-up.
            raise ProviderError("suggestions run on Claude, Bedrock, OpenAI or Ollama; Copilot is a follow-up")
        else:
            model = build_model(self.config, self.config.provider, "fast")
        events = EventBus(run_dir / "run.log.jsonl")
        if on_event:
            events.subscribe(on_event)
        return asyncio.run(suggest(model, run_dir, kind, index, brief, script, spec, events, fresh))  # type: ignore[arg-type]

    def load(self, run_dir: Path, on_event: Callable[[Event], None] | None = None) -> RunContext:
        brief = Brief.model_validate(yaml.safe_load((run_dir / "brief.yaml").read_text()))
        self._dependencies(local=bool(brief.recap))
        ctx = self._context(run_dir.resolve(), brief, on_event)
        if (run_dir / "checkpoint.json").exists():
            ctx.restore()
        return ctx

    def save_script(self, run_dir: Path, script: Script) -> None:
        self.require_status(run_dir, {"awaiting_script"})
        temporary = run_dir / "script.tmp"
        temporary.write_text(script.model_dump_json(indent=2))
        temporary.replace(run_dir / "script.json")

    @staticmethod
    def require_status(run_dir: Path, allowed: set[str]) -> str:
        status = json.loads((run_dir / "status.json").read_text())["status"]
        if status not in allowed:
            raise ValueError(f"run is {status}; expected {', '.join(sorted(allowed))}")
        return status

    def regenerate_script(
        self, run_dir: Path, note: str = "", suggestion: str | None = None, beat: int | None = None
    ) -> RunResult:
        from reelhive.agents.script_writer import ScriptWriterNode

        self.require_status(run_dir, {"awaiting_script"})
        ctx = self.load(run_dir)
        push_version(run_dir, "script", (run_dir / "script.json").read_text(), suggestion)
        ctx.note = f"Change only beat {beat}: {note}" if beat else note
        ctx.completed.discard("script")
        asyncio.run(ScriptWriterNode().invoke_async("Rewrite script", {"ctx": ctx}))
        if suggestion:
            ctx.events.emit("suggestion.applied", target="beat", index=beat, label=suggestion, note=note)
        return RunResult(run_dir, "awaiting_script")

    def undo_script(self, run_dir: Path) -> RunResult:
        """Restore the script as it was before the last regeneration."""
        self.require_status(run_dir, {"awaiting_script"})
        text, suggestion = pop_version(run_dir, "script")
        self.save_script(run_dir, Script.model_validate_json(text))
        EventBus(run_dir / "run.log.jsonl").emit("version.restored", target="script", index=None, suggestion=suggestion)
        return RunResult(run_dir, "awaiting_script")

    def refresh_scenes(self, ctx: RunContext) -> None:
        from reelhive.agents.plan import intro_position
        from reelhive.nodes.narrate_node import narrate
        from reelhive.nodes.timing_node import apply_timing
        from reelhive.visuals.resolver import resolve

        assert ctx.spec
        for scene in ctx.spec.scenes:
            if (
                ctx.narrated.get(scene.index, ("",))[0] != scene.narration
                or ctx.voiced.get(scene.index) != (scene.voice_override or ctx.brief.voice).record()
            ):
                narrate(ctx, scene.index, scene.narration)
        resolve(ctx)
        ctx.spec.intro_at = intro_position(ctx.spec.scenes, ctx.brief.cold_open)
        apply_timing(ctx.spec, ctx.narrated, ctx.brief, ctx.words)
        self._reopen_finishing(ctx)
        ctx.checkpoint()

    @staticmethod
    def validate_board(spec: SceneSpec) -> None:
        from reelhive.nodes.timing_node import MAX_BEATS

        if len(spec.scenes) > MAX_BEATS:
            raise ValueError(f"storyboards support at most {MAX_BEATS} scenes")
        if any(not s.narration.strip() for s in spec.scenes):
            raise ValueError("enter narration for every scene")

    def save_spec(self, run_dir: Path, spec: SceneSpec, *, storyboard: bool = False) -> RunResult:
        self.require_status(run_dir, {"awaiting_scenes", "stopped", "done"})
        ctx = self.load(run_dir)
        assert ctx.spec
        originals = {s.index: s for s in ctx.spec.scenes}
        if storyboard:
            self.validate_board(spec)
        elif len(spec.scenes) != len(originals) or [s.index for s in spec.scenes] != list(
            range(1, len(spec.scenes) + 1)
        ):
            raise ValueError("scene edits must preserve scene count and consecutive indices")
        # In a storyboard the incoming index identifies the original scene, including copies.
        # Unknown indices are new scenes. Only the server assigns output positions and files.
        snapshots: dict[int, VisualAsset | None] = {}
        for position, scene in enumerate(spec.scenes, 1):
            old = originals.get(scene.index)
            scene.visual = old.visual if old and scene.visual_request == old.visual_request else None
            if storyboard and scene.visual:
                if scene.index not in snapshots:
                    snapshots[scene.index] = snapshot_visual(run_dir, scene.visual)
                scene.visual = snapshots[scene.index]
            scene.image_approved = bool(scene.visual and scene.image_approved)
            scene.audio = None
            scene.index = position
        if storyboard:
            for cache in (ctx.narrated, ctx.voiced, ctx.words):
                for index in list(cache):
                    if index > len(spec.scenes):
                        del cache[index]
        ctx.spec.scenes = spec.scenes
        if spec.intro and ctx.spec.intro:  # only the words are editable; address and length are set by code
            ctx.spec.intro.title, ctx.spec.intro.tagline = spec.intro.title, spec.intro.tagline
        ctx.spec.music_volume = spec.music_volume
        self.refresh_scenes(ctx)
        if storyboard:
            # Regeneration history is positional. Never undo onto an unrelated scene.
            archive = run_dir / "versions" / datetime.now().strftime("board_%Y%m%d_%H%M%S_%f")
            for folder in (run_dir / "versions").glob("scene_*"):
                archive.mkdir(exist_ok=True)
                folder.rename(archive / folder.name)
        self._status(ctx, "awaiting_scenes")
        ctx.events.emit("spec.edited", scenes=[s.index for s in spec.scenes])
        return RunResult(run_dir, "awaiting_scenes")

    def approve_scenes(self, run_dir: Path, on_event: Callable[[Event], None] | None = None) -> RunResult:
        self.require_status(run_dir, {"awaiting_scenes", "stopped"})
        ctx = self.load(run_dir, on_event)
        assert ctx.spec
        ctx.spec = SceneSpec.model_validate_json((run_dir / "spec.json").read_text())
        if "scenes" in LEVELS[ctx.brief.level].approval_stops and any(
            s.visual and not s.image_approved for s in ctx.spec.scenes
        ):
            raise ValueError("approve every scene image before rendering")
        ctx.stage = "finish"
        # Approving again (after edits, or a stopped run) must re-check, not replay the old gate results.
        self._reopen_finishing(ctx)
        ctx.checkpoint()
        return asyncio.run(self.run_async(ctx, approved=True))

    def regenerate_scene(self, run_dir: Path, index: int, note: str = "", suggestion: str | None = None) -> RunResult:
        from reelhive.agents.plan import ScenePlan, brief_block, keep_direction
        from reelhive.agents.scene_planner import ScenePlannerNode

        self.require_status(run_dir, {"awaiting_scenes", "stopped", "done"})
        ctx = self.load(run_dir)
        assert ctx.spec
        if not 1 <= index <= len(ctx.spec.scenes):
            raise ValueError("scene index is out of range")
        old = ctx.spec.scenes[index - 1]
        push_version(run_dir, f"scene_{index:02d}", old.model_dump_json(), suggestion)

        class Regenerate(ScenePlannerNode):
            def build_prompt(self, ctx):
                return (
                    f"{brief_block(ctx.brief)}\nRegenerate exactly this one scene: {old.model_dump_json()}"
                    f"\nNote: {note}. You may rewrite narration. Return a plan containing exactly one scene."
                )

            def apply(self, ctx, out: ScenePlan):
                if len(out.scenes) != 1:
                    raise ValueError("regeneration must return exactly one scene")
                planned = out.scenes[0]
                result = planned.to_scene(index, planned.narration or old.narration)
                result.voice_override, result.duration_override = old.voice_override, old.duration_override
                keep_direction(planned, result, old)
                ctx.spec.scenes[index - 1] = result

        # Use the agent executor without the planner's catalog/spec initialization.
        from reelhive.nodes.base import AgentNode

        asyncio.run(AgentNode.execute(Regenerate(), ctx))
        self.refresh_scenes(ctx)
        self._status(ctx, "awaiting_scenes")
        ctx.events.emit("spec.edited", scenes=[index], note=note)
        if suggestion:
            ctx.events.emit("suggestion.applied", target="scene", index=index, label=suggestion, note=note)
        return RunResult(run_dir, "awaiting_scenes")

    def undo_scene(self, run_dir: Path, index: int) -> RunResult:
        """Put scene `index` back as it was before its last regeneration (re-voiced and re-timed)."""
        from pydantic import TypeAdapter

        from reelhive.schemas.scene_spec import Scene

        self.require_status(run_dir, {"awaiting_scenes", "stopped", "done"})
        text, suggestion = pop_version(run_dir, f"scene_{index:02d}")
        spec = SceneSpec.model_validate_json((run_dir / "spec.json").read_text())
        spec.scenes[index - 1] = TypeAdapter(Scene).validate_json(text)
        result = self.save_spec(run_dir, spec)
        EventBus(run_dir / "run.log.jsonl").emit("version.restored", target="scene", index=index, suggestion=suggestion)
        return result

    def preview_scene(self, run_dir: Path, index: int) -> Path:
        """Render one scene of spec.json, silent and without the credit, to previews/scene_NN.mp4."""
        from reelhive.schemas.scene_spec import SceneSpec

        run_dir = run_dir.resolve()
        spec = SceneSpec.model_validate_json((run_dir / "spec.json").read_text())
        scene = next((s for s in spec.scenes if s.index == index), None)
        if scene is None:
            raise ValueError(f"scene {index} does not exist (1-{len(spec.scenes)})")
        previous = (
            spec.scenes[index - 2].visual if index > 1 and not (spec.intro and spec.intro_at == index - 1) else None
        )
        length = scene.duration or 4.0
        one = spec.model_copy(
            update={
                "scenes": [scene.model_copy(update={"index": 1, "start": 0.0, "duration": length})],
                "duration": length,
                "preview_context": previous.file if previous and previous.media == "image" else None,
                "credit": None,
                "intro": None,
                "intro_at": 0,
                "music": None,
            }
        )
        # The renderer embeds images relative to the spec's folder, so the preview spec sits in the run folder.
        spec_path = run_dir / f".preview_{index:02d}.json"
        out = run_dir / "previews" / f"scene_{index:02d}.mp4"
        out.parent.mkdir(exist_ok=True)
        spec_path.write_text(one.model_dump_json())
        if self._renderer is None:  # previews need only the renderer, not models or TTS
            from reelhive.render.bridge import render

            self._renderer = render
        try:
            self._renderer(spec_path, out, lambda _: None)
        finally:
            spec_path.unlink(missing_ok=True)
        return out

    # Publishing: copy is drafted by one graph and posted by another, after the user approves it.

    @staticmethod
    def _publish_context(ctx: RunContext, nodes: list[str]) -> None:
        """Publishing nodes run again on every request (a later job may pick other platforms)."""
        ctx.completed.difference_update(nodes)

    def draft_posts(
        self, run_dir: Path, platforms: list[Platform], on_event: Callable[[Event], None] | None = None
    ) -> PublishJob:
        """Check the chosen platforms and draft the copy for each; nothing is posted."""
        from reelhive.graphs.publish import COPY_NODES, build_copy_graph

        run_dir = run_dir.resolve()
        self.require_status(run_dir, {"done"})
        self._dependencies()
        ctx = self.load(run_dir, on_event)
        previous = self.publish_job(run_dir)
        if previous and previous.status == "publishing":
            raise ValueError("this run is being published; wait for it to finish")
        ctx.publish = PublishJob(platforms=platforms)
        if previous:  # keep what is already live, so it is never posted twice
            ctx.publish.results = {p: r for p, r in previous.results.items() if r.status == "published"}
        self._publish_context(ctx, list(COPY_NODES))
        asyncio.run(build_copy_graph().invoke_async("Draft the posts", {"ctx": ctx}))
        job = ctx.publish
        job.status = "blocked" if job.failures or job.posts is None else "awaiting_approval"
        ctx.save_publish()
        ctx.events.emit(
            "publish.drafted", platforms=job.platforms, status=job.status, failures=job.failures, warnings=job.warnings
        )
        return job

    def publish_job(self, run_dir: Path) -> PublishJob | None:
        """The run's publishing job. One left `publishing` with no process holding its lock was interrupted: posts
        caught mid-upload are marked failed, since only the platform knows whether they went through."""
        path = run_dir / "publish" / "job.json"
        if not path.is_file():
            return None
        job = PublishJob.model_validate_json(path.read_text())
        if job.status == "publishing" and not (run_dir / ".publish.lock").exists():
            for result in job.results.values():
                if result.status == "publishing":
                    result.status = "failed"
                    result.error = "interrupted during upload: check the platform before publishing again"
            job.settle()
            if job.status == "publishing":
                job.status = "failed"
        return job

    def save_posts(self, run_dir: Path, posts: PostCopy) -> PublishJob:
        """The user's edits to the drafted copy, held to the same platform limits."""
        job = self.publish_job(run_dir)
        if job is None or job.posts is None:
            raise ValueError("draft the posts first")
        if job.status == "publishing":
            raise ValueError("this run is being published; wait for it to finish")
        job.posts = posts
        job = PublishJob.model_validate(job.model_dump())  # copy must still match the chosen platforms
        temporary = run_dir / "publish" / "job.tmp"
        temporary.write_text(job.model_dump_json(indent=2))
        temporary.replace(run_dir / "publish" / "job.json")
        return job

    def publish(self, run_dir: Path, on_event: Callable[[Event], None] | None = None) -> PublishJob:
        """Post the approved copy to every chosen platform that isn't live yet, in parallel. Calling this is the
        approval: the CLI and the studio ask the user to confirm first."""
        from reelhive.graphs.publish import build_post_graph, post_names

        run_dir = run_dir.resolve()
        lock = run_dir / ".publish.lock"
        try:
            with lock.open("x"):
                pass
        except FileExistsError as e:
            raise ValueError(f"this run is already being published; if no other process is, delete {lock}") from e
        try:
            ctx = self.load(run_dir, on_event)
            job = ctx.publish = self.publish_job(run_dir)
            if job is None or job.posts is None:
                raise ValueError("draft and review the posts first")
            if job.status not in ("awaiting_approval", "partial", "failed"):
                raise ValueError(f"publishing is {job.status}; nothing to post")
            pending = [p for p in job.platforms if job.results.get(p, PostResult()).status != "published"]
            job.status = "publishing"
            ctx.save_publish()
            self._publish_context(ctx, ["ready", *post_names(pending)])
            try:
                asyncio.run(build_post_graph(pending).invoke_async("Publish the video", {"ctx": ctx}))
            finally:
                if job.failures:  # `ready` found a problem: nothing was sent
                    job.status = "blocked"
                else:
                    job.settle()
                    if job.status == "publishing":
                        job.status = "failed"
                ctx.save_publish()
            return job
        finally:
            lock.unlink(missing_ok=True)

    def cancel(self, run_dir: Path) -> None:
        (run_dir / "cancel.requested").touch()

    def resume(self, run_dir: Path, on_event: Callable[[Event], None] | None = None) -> RunResult:
        self.require_status(run_dir, {"interrupted", "failed", "cancelled"})
        (run_dir / "cancel.requested").unlink(missing_ok=True)
        ctx = self.load(run_dir, on_event)
        return asyncio.run(self.run_async(ctx, approved=ctx.stage != "draft"))
