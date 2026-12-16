"""ReelHive command-line interface.

* ``run``     — brief in, video out.
* ``doctor``  — check every dependency and API key.
* ``publish`` — draft the posts for a finished video and publish them after you confirm.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

import typer
import yaml
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from reelhive import __version__
from reelhive.config import load_config
from reelhive.core.events import Event
from reelhive.schemas.brief import Brief
from reelhive.schemas.publish import PLATFORMS as PLATFORM_NAMES
from reelhive.schemas.publish import Platform

app = typer.Typer(add_completion=False, help="Turn a short brief into a narrated, scored video.")
console = Console()


def _version_callback(value: bool):
    if value:
        console.print(f"ReelHive {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    _version: bool = typer.Option(
        False, "--version", callback=_version_callback, is_eager=True, help="Show version and exit."
    ),
):
    """ReelHive — brief in, video out."""


def _printer(verbose: bool):
    last_progress = {"value": -1.0}

    def on_event(e: Event) -> None:
        d = e.data
        if e.type == "node.started":
            console.print(f"[bold]▸ {d['node']}[/bold]")
        elif e.type == "node.task":
            if "progress" in d:
                step = int(d["progress"] * 10)
                if step == last_progress["value"]:
                    return
                last_progress["value"] = step
                console.print(f"  [dim]{d['node']} · {d['task']} {d['progress']:.0%}[/dim]")
            else:
                console.print(f"  [dim]{d['node']} · {d['task']}[/dim]")
        elif e.type == "node.finished":
            if d["status"] == "completed":
                tokens = f" · {d['tokens']:,} tokens" if d.get("tokens") else ""
                console.print(f"[green]✓ {d['node']}[/green] [dim]{d['seconds']}s{tokens}[/dim]")
            else:
                console.print(f"[red]✗ {d['node']}[/red] {d.get('error', '')}")
        elif e.type == "node.skipped":
            console.print(f"[dim]– {d['node']} skipped[/dim]")
        elif e.type == "gate.result":
            mark = "[green]✓[/green]" if d["passed"] else "[red]✗[/red]"
            console.print(f"  {mark} {d['check']}: {d['value']} [dim]({d['threshold']})[/dim]")
        elif e.type == "critic.verdict":
            scores = ", ".join(f"{k} {v}" for k, v in d["scores"].items())
            console.print(f"  critic: {'pass' if d['passed'] else 'fail'} [dim]({scores})[/dim]")
            for reason in d["reasons"]:
                console.print(f"    [yellow]• {reason}[/yellow]")
        elif e.type == "publish.posted":
            console.print(f"  [green]✓ {d['platform']}[/green] {d.get('url') or ''} [dim]{d.get('note') or ''}[/dim]")
        elif e.type == "publish.failed":
            console.print(f"  [red]✗ {d['platform']}[/red] {d['error']}")
        elif e.type == "fix.diff":
            console.print(f"  [yellow]fix changed {len(d['changes'])} scenes[/yellow]")
        elif e.type == "agent.text" and verbose:
            console.print(d["text"], end="", markup=False, highlight=False)

    return on_event


@app.command()
def recap(
    repo: list[str] = typer.Option([], "--repo", help="Local Git checkout or public GitHub URL. Repeat for more."),
    highlight: list[str] = typer.Option([], "--highlight", help="Personal win, up to 80 characters. Repeat for more."),
    project: str | None = typer.Option(None, "--project"),
    year: int | None = typer.Option(None, "--year"),
    format: str = typer.Option("16:9", "--format", help="9:16, 16:9 or 1:1."),
    template: str = typer.Option("showcase", "--template", help="showcase or classic."),
    media_dir: Path | None = typer.Option(
        None,
        "--media-dir",
        exists=True,
        file_okay=False,
        help="Extra product screenshots named after each app, tool or game.",
    ),
    music: str = typer.Option("feel-good.mp3", "--music", help="Bundled track filename, or none."),
    narrate: bool = typer.Option(False, "--narrate", help="Speak the short motivational notes locally."),
    voice: str = typer.Option("af_heart", "--voice", help="Named Kokoro voice."),
    mr_d: bool = typer.Option(False, "--mr-d", help="Include the Mr.D credit."),
    capture: bool = typer.Option(
        False, "--capture", help="Fill missing screenshots using public pages and linked public GitHub repositories."
    ),
    site_url: str | None = typer.Option(
        None, "--site-url", help="Public HTTPS site for the project and relative product links. Enables capture."
    ),
    product_url: list[str] = typer.Option(
        [],
        "--product-url",
        help="Optional Name=https://example.com/demo for a product missing a screenshot. Repeat as needed.",
    ),
    github_stats: bool = typer.Option(
        False, "--github-stats", help="Read release and Actions totals for GitHub origins with your signed-in gh CLI."
    ),
    director: bool | None = typer.Option(
        None,
        "--director/--no-director",
        help="Send recap text to the configured script model by default. Use --no-director for the local template.",
    ),
    direction: str = typer.Option("", "--direction", help="Creative focus. Enables AI unless --no-director is set."),
    no_activity: bool = typer.Option(False, "--no-activity", help="Skip tag, release and pipeline statistics."),
    no_portfolio: bool = typer.Option(False, "--no-portfolio", help="Skip site catalogs and publications."),
    no_milestones: bool = typer.Option(False, "--no-milestones", help="Omit commit subjects."),
    preview: bool = typer.Option(False, "--preview", help="Print all cards without rendering."),
    config_file: Path = typer.Option(None, "--config", exists=True, dir_okay=False),
):
    """Celebrate a year of achievements with music and animated highlights."""
    from datetime import UTC, datetime

    from reelhive.core.recap import analyze
    from reelhive.core.service import Service
    from reelhive.nodes.recap_node import cards, recap_brief
    from reelhive.schemas.recap import Recap, RecapRequest

    try:
        request = RecapRequest(
            year=year if year is not None else datetime.now(UTC).year,
            project=project,
            repos=repo,
            highlights=highlight,
            creative_director=True if direction and director is None else director,
            direction=direction,
            milestones=not no_milestones,
            portfolio=not no_portfolio,
            capture=capture or bool(site_url or product_url),
            product_urls=product_url,
            site_url=site_url,
            github_stats=github_stats,
            activity=not no_activity,
            media_dir=str(media_dir) if media_dir else None,
        )
        config = load_config(config_file)
        plan = Recap.model_validate(
            analyze(request, config.runs_dir, config=config).model_dump()
            | {
                "mr_d": mr_d,
                "format": format,
                "template": template,
                "music": None if music == "none" else music,
                "narrator": narrate,
                "voice": voice,
            }
        )
        if plan.director_status:
            console.print(plan.director_status, markup=False)
        for note in plan.analysis_notes:
            console.print(note, markup=False)
        for card in cards(plan):
            console.print(f"{card.kicker + ' · ' if card.kicker else ''}{card.headline} — {card.subline}", markup=False)
            if narrate and card.note:
                console.print(f"  Narrator · {card.note}", markup=False)
            if template == "showcase" and (card.images or card.icon):
                console.print(f"  Images · {len(card.images) + bool(card.icon)}")
        if preview:
            return
        result = Service(config).run(recap_brief(plan), on_event=_printer(False))
    except Exception as error:
        console.print(str(error), style="red", markup=False)
        raise typer.Exit(1) from error
    _outcome(result)
    if result.status != "done":
        raise typer.Exit(1)


@app.command()
def run(
    brief_files: list[Path] = typer.Argument(
        ..., exists=True, dir_okay=False, help="Brief YAML files; several make one video each, in turn."
    ),
    config_file: Path = typer.Option(None, "--config", exists=True, dir_okay=False, help="config.yaml path."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Stream agent output."),
):
    """Make a video from each brief."""
    from reelhive.core.service import Service
    from reelhive.providers.factory import ProviderError

    briefs = []
    for brief_file in brief_files:  # every brief is checked before the first one spends a token
        try:
            briefs.append(Brief.model_validate(yaml.safe_load(brief_file.read_text())))
        except ValidationError as e:
            console.print(f"[red]Invalid {brief_file}:[/red]")
            for err in e.errors():
                console.print(f"  • {'.'.join(str(p) for p in err['loc']) or 'root'}: {err['msg']}")
            raise typer.Exit(2) from e
    try:
        config = load_config(config_file)
    except ValidationError as e:
        console.print("[red]Invalid config:[/red]")
        for err in e.errors():
            console.print(f"  • {'.'.join(str(p) for p in err['loc']) or 'root'}: {err['msg']}")
        raise typer.Exit(2) from e

    service = Service(config)
    outcomes = []
    for brief_file, brief in zip(brief_files, briefs, strict=True):
        if len(briefs) > 1:
            console.rule(f"[bold]{brief_file}[/bold]")
        try:
            result = service.run(brief, on_event=_printer(verbose))
        except ProviderError as e:
            console.print(f"[red]{e}[/red]")
            raise typer.Exit(2) from e  # the same provider fails every brief
        except Exception as e:
            console.print(f"[red]Run failed:[/red] {e}")
            outcomes.append((brief_file, "failed", str(e)))
            continue
        outcomes.append((brief_file, result.status, _outcome(result)))
    if len(briefs) > 1:
        console.rule("[bold]Batch[/bold]")
        for brief_file, status, detail in outcomes:
            color = "green" if status == "done" else "yellow" if status.startswith("awaiting") else "red"
            console.print(f"[{color}]{status}[/{color}] {brief_file} [dim]{detail}[/dim]")
    if any(status not in ("done", "awaiting_script") for _, status, _ in outcomes):
        raise typer.Exit(1)


def _outcome(result) -> str:
    """Print where a run ended and what to do next; return a one-line summary for a batch."""
    if result.status == "done":
        console.print(f"\n[bold green]Video ready:[/bold green] {result.video}")
        return str(result.video)
    if result.status == "awaiting_script":
        console.print(f"\n[bold]Script ready for review:[/bold] {result.run_dir / 'script.json'}")
        console.print(f"Edit that file if needed, then run: reelhive approve {result.run_dir}")
        return f"reelhive approve {result.run_dir}"
    console.print("\n[bold red]Stopped before rendering.[/bold red] The spec still fails these checks:")
    for line in result.report:
        console.print(f"  • {line}")
    console.print(f"[dim]Run folder: {result.run_dir}[/dim]")
    return str(result.run_dir)


class CutTarget(StrEnum):
    reels = "reels"
    shorts = "shorts"
    tiktok = "tiktok"


class CutFormat(StrEnum):
    landscape = "16:9"
    portrait = "9:16"
    square = "1:1"


@app.command()
def cut(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="A finished (or drafted) run."),
    platform: CutTarget = typer.Option(None, "--for", help="Cut it for Instagram Reels, YouTube Shorts or TikTok."),
    duration: int = typer.Option(None, "--duration", min=15, max=180, help="Seconds (30 for a platform by default)."),
    format: CutFormat = typer.Option(None, "--format", help="16:9, 9:16 or 1:1."),
    config_file: Path = typer.Option(None, "--config", exists=True, dir_okay=False, help="config.yaml path."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Stream agent output."),
):
    """Make a new cut of a video: another platform, length or format, from the same story and material."""
    from reelhive.core.cut import cut_brief, parent_brief
    from reelhive.core.service import Service

    if not (platform or duration or format):
        console.print("[red]Say what to cut it for:[/red] --for reels|shorts|tiktok, --duration or --format")
        raise typer.Exit(2)
    try:
        brief = cut_brief(parent_brief(run_dir), platform and platform.value, duration, format and format.value)
    except (ValidationError, OSError) as e:
        console.print(f"[red]Can't cut {run_dir}:[/red] {e}")
        raise typer.Exit(2) from e
    try:
        result = Service(load_config(config_file)).cut(run_dir, brief, on_event=_printer(verbose))
    except ValueError as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(2) from e
    _outcome(result)
    if result.status not in ("done", "awaiting_script"):
        raise typer.Exit(1)


@app.command()
def doctor(config_file: Path = typer.Option(None, "--config", exists=True)):
    """Check every dependency and API key."""
    from reelhive.doctor import run_checks

    results = run_checks(load_config(config_file))
    table = Table(title="ReelHive doctor")
    table.add_column("Check")
    table.add_column("Status")
    table.add_column("Detail")
    for r in results:
        status = "[green]ok[/green]" if r.ok else ("[red]missing[/red]" if r.required else "[yellow]warn[/yellow]")
        table.add_row(r.name, status, r.detail)
    console.print(table)
    if any(r.required and not r.ok for r in results):
        raise typer.Exit(1)


@app.command()
def approve(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
):
    """Approve the saved script.json and continue a medium run."""
    from reelhive.config import Config
    from reelhive.core.service import Service

    try:
        config = Config.model_validate_json((run_dir / "config.json").read_text())
        result = Service(config).approve(run_dir, on_event=_printer(verbose))
    except Exception as e:
        console.print(f"[red]Approval failed:[/red] {e}")
        raise typer.Exit(1) from e
    if result.status == "awaiting_scenes":
        console.print(f"Scenes ready: {result.run_dir / 'spec.json'}. Review images, then use approve-scenes.")
        return
    if result.status != "done":
        console.print(f"[red]Stopped:[/red] {'; '.join(result.report)}")
        raise typer.Exit(1)
    console.print(f"[green]Video ready:[/green] {result.video}")


@app.command()
def login(url: str, output: Path = typer.Option(Path("auth.json"), "--output")):
    """Sign in manually and save a private browser session for screenshots."""
    from reelhive.visuals.login import login as save_login

    save_login(url, output)
    console.print(f"Session saved to {output}")


@app.command()
def capture(
    brief_file: Path = typer.Argument(..., exists=True, dir_okay=False),
    output: Path = typer.Option(Path("runs/capture"), "--output"),
):
    """Preview masked screenshots before making a video."""
    from reelhive.visuals.capture import capture as screenshot
    from reelhive.visuals.capture import discover

    brief = Brief.model_validate(yaml.safe_load(brief_file.read_text()))
    options = brief.visuals.screenshots
    if options is None:
        raise typer.BadParameter("brief has no screenshot source")
    output.mkdir(parents=True, exist_ok=True)
    for i, page in enumerate(discover(options, brief.format), 1):
        path = output / f"page_{i:02d}.png"
        screenshot(options, brief.format, page["route"], path)
        console.print(f"{path}: {page['title']}")


@app.command()
def models(
    provider: str = typer.Option("copilot", "--provider"),
    config_file: Path = typer.Option(None, "--config", exists=True),
):
    """List Copilot's available models, or configured models for another provider."""
    import asyncio

    from reelhive.providers.copilot.node import list_models

    try:
        if provider == "copilot":
            names = asyncio.run(list_models())
        else:
            config = load_config(config_file)
            if provider not in config.models:
                raise ValueError(f"no models configured for {provider}")
            names = list(config.models[provider].model_dump().values())
        for name in names:
            console.print(name)
    except Exception as e:
        console.print(f"[red]Cannot list models:[/red] {e}")
        raise typer.Exit(1) from e


@app.command("eval")
def eval_(
    providers: str | None = typer.Option(
        None, "--providers", help="Providers to compare. Defaults to the configured provider."
    ),
    set_name: str = typer.Option("core", "--set", help="Brief set from evals/datasets/sets.yaml."),
    judge: str | None = typer.Option(
        None, "--judge", help="Strong-tier judge. Defaults to the first provider. Use 'none' for metrics only."
    ),
    baseline: Path = typer.Option(None, "--baseline", exists=True, dir_okay=False, help="Fail on >5% regressions."),
    save_baseline: Path = typer.Option(None, "--save-baseline", dir_okay=False, help="Write results as a baseline."),
    out: Path = typer.Option(Path("evals/reports"), "--out", help="Report directory."),
    config_file: Path = typer.Option(None, "--config", exists=True, dir_okay=False, help="config.yaml path."),
    concurrency: int = typer.Option(4, "--concurrency", min=1, help="Briefs evaluated at once."),
):
    """Score scripts, specs and image prompts across providers (no video, no paid images)."""
    import asyncio
    import json
    import sys

    from reelhive.config import REPO_ROOT
    from reelhive.providers.factory import ProviderError

    sys.path.insert(0, str(REPO_ROOT))  # ponytail: evals/ ships with the clone, not the wheel
    from evals.metrics.judge import build_judge
    from evals.run import gate, run_eval_async

    config = load_config(config_file)
    chosen: list[str] = (
        [p.strip() for p in providers.split(",") if p.strip()] if providers is not None else [config.provider]
    )
    if not chosen:
        raise typer.BadParameter("Choose at least one provider.", param_hint="--providers")
    judge = judge or chosen[0]
    if baseline and save_baseline:
        raise typer.BadParameter("Use either --baseline or --save-baseline.")
    if baseline:
        saved = json.loads(baseline.read_text())
        if saved["set"] != set_name or saved.get("judge", judge) != judge:
            raise typer.BadParameter("Baseline set or judge does not match this evaluation.", param_hint="--baseline")
        if set(chosen) - saved["providers"].keys():
            raise typer.BadParameter("Baseline is missing a selected provider.", param_hint="--baseline")
    try:
        judge_model = build_judge(config, judge)
        report = asyncio.run(run_eval_async(chosen, config, set_name, judge_model, out, concurrency=concurrency))
    except (ProviderError, KeyError) as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(2) from e
    console.print(f"Report: {report['dir']}/report.md")
    errors = [r for r in report["records"] if r.get("error") or r.get("judge_error")]
    for r in errors:
        stage = "generation" if r.get("error") else "judging"
        console.print(f"{r['provider']} / {r['brief']}: {stage} failed", markup=False)
    if errors or not report["records"] or any(not stats["success"] for stats in report["providers"].values()):
        console.print("[red]Evaluation incomplete. Check the report before retrying.[/red]")
        raise typer.Exit(1)
    if save_baseline:
        save_baseline.parent.mkdir(parents=True, exist_ok=True)
        save_baseline.write_text(
            json.dumps({"set": set_name, "judge": judge, "providers": report["providers"]}, indent=2) + "\n"
        )
        console.print(f"Baseline saved: {save_baseline}")
    if baseline:
        problems = gate(report["providers"], saved["providers"])
        for line in problems:
            console.print(f"[red]✗ {line}[/red]")
        if problems:
            raise typer.Exit(1)
        console.print("[green]✓ No regressions against the baseline.[/green]")


@app.command()
def suggest(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Run folder."),
    scene: int = typer.Option(None, "--scene", min=1, help="Scene number (needs spec.json)."),
    beat: int = typer.Option(None, "--beat", min=1, help="Beat number of script.json."),
    apply: int = typer.Option(None, "--apply", min=1, max=4, help="Apply suggestion N (regenerates that beat/scene)."),
    more: bool = typer.Option(False, "--more", help="Ask for a fresh set instead of the cached one."),
):
    """Suggest 3-4 quick edits for one beat or scene (the same suggestions the UI shows as buttons)."""
    from reelhive.config import Config
    from reelhive.core.service import Service
    from reelhive.providers.factory import ProviderError

    if (scene is None) == (beat is None):
        console.print("[red]Pass exactly one of --scene or --beat.[/red]")
        raise typer.Exit(2)
    kind, index = ("scene", scene) if scene is not None else ("beat", beat)
    try:
        config = Config.model_validate_json((run_dir / "config.json").read_text())
        service = Service(config)
        result = service.suggest(run_dir, kind, index, fresh=more)
    except (ProviderError, ValueError, FileNotFoundError) as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(1) from e
    console.print(f"[bold]Suggestions for {kind} {index}[/bold]")
    for n, s in enumerate(result.suggestions, start=1):
        console.print(f"  [bold]{n}. {s.label}[/bold]  [dim]{s.instruction}[/dim]")
    if apply is None:
        console.print(f"[dim]Apply one with --apply N; undo with reelhive undo {run_dir} --{kind} {index}[/dim]")
        return
    if apply > len(result.suggestions):
        console.print(f"[red]There are only {len(result.suggestions)} suggestions.[/red]")
        raise typer.Exit(2)
    chosen = result.suggestions[apply - 1]
    try:
        if kind == "scene":
            service.regenerate_scene(run_dir, index, chosen.instruction, suggestion=chosen.label)
        else:
            service.regenerate_script(run_dir, chosen.instruction, suggestion=chosen.label, beat=index)
    except (ProviderError, ValueError) as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(1) from e
    console.print(f"[green]Applied:[/green] {chosen.label}")


@app.command()
def ui(
    port: int = typer.Option(0, min=0, max=65535),
    no_open: bool = typer.Option(False, "--no-open"),
    runs_dir: Path = typer.Option(None, "--runs-dir"),
    config_file: Path = typer.Option(None, "--config", exists=True),
):
    """Open the local editing studio, served only on 127.0.0.1."""
    from reelhive.server.app import serve

    config = load_config(config_file)
    if runs_dir:
        config.runs_dir = runs_dir
    serve(config, port, not no_open)


@app.command("approve-scenes")
def approve_scenes(run_dir: Path = typer.Argument(..., exists=True, file_okay=False)):
    """Approve a high-level scene spec after reviewing its images."""
    from reelhive.config import Config
    from reelhive.core.service import Service
    from reelhive.schemas.scene_spec import SceneSpec

    service = Service(Config.model_validate_json((run_dir / "config.json").read_text()))
    service.save_spec(run_dir, SceneSpec.model_validate_json((run_dir / "spec.json").read_text()))
    result = service.approve_scenes(run_dir, _printer(False))
    console.print(f"{result.status}: {result.video or result.report}")
    if result.status != "done":
        raise typer.Exit(1)


@app.command()
def regen(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False),
    scene: int = typer.Option(..., "--scene", min=1),
    note: str = typer.Option("", "--note"),
):
    """Regenerate one scene and return to image/spec approval."""
    from reelhive.config import Config
    from reelhive.core.service import Service

    result = Service(Config.model_validate_json((run_dir / "config.json").read_text())).regenerate_scene(
        run_dir, scene, note
    )
    console.print(f"Scene {scene} ready for review: {result.run_dir / 'spec.json'}")


@app.command()
def resume(run_dir: Path = typer.Argument(..., exists=True, file_okay=False)):
    """Resume an interrupted run from its last completed nodes."""
    from reelhive.config import Config
    from reelhive.core.service import Service

    result = Service(Config.model_validate_json((run_dir / "config.json").read_text())).resume(run_dir, _printer(False))
    console.print(f"{result.status}: {result.video or result.run_dir}")


@app.command()
def init(
    folder: Path = typer.Argument(Path("."), file_okay=False, help="Where to write brief.yaml and config.yaml."),
):
    """Write a starter brief.yaml and config.yaml to edit (existing files are kept)."""
    import shutil

    from reelhive.config import REPO_ROOT

    folder.mkdir(parents=True, exist_ok=True)
    for source, name in (
        (REPO_ROOT / "examples/briefs/low.yaml", "brief.yaml"),
        (REPO_ROOT / "config.example.yaml", "config.yaml"),
    ):
        target = folder / name
        if target.exists():
            console.print(f"[dim]kept {target}[/dim]")
        else:
            shutil.copyfile(source, target)
            console.print(f"[green]wrote {target}[/green]")
    console.print(f"Next: edit {folder / 'brief.yaml'}, then [bold]reelhive run {folder / 'brief.yaml'}[/bold]")


@app.command()
def voices():
    """List the Kokoro voices a brief can choose with voice.gender and voice.accent, or by voice.name."""
    from reelhive.audio.tts.kokoro import VOICES
    from reelhive.schemas.voice import CHARACTERS

    table = Table(title="Voices (Kokoro)")
    table.add_column("gender")
    table.add_column("accent")
    table.add_column("Kokoro voice")
    for (gender, accent), voice in VOICES.items():
        table.add_row(gender, accent, voice)
    console.print(table)
    named = Table(title="Named voices (voice.name)")
    named.add_column("name")
    named.add_column("character")
    for name, character in CHARACTERS.items():
        named.add_row(name, character)
    console.print(named)
    console.print("[dim]voice.speed takes 0.8-1.2; accent and speed need level medium or high.[/dim]")


@app.command()
def preview(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Run folder with a spec.json."),
    scene: int = typer.Option(..., "--scene", min=1, help="Scene number to render."),
):
    """Render one scene of a run's spec (silent, no credit) to check how it looks."""
    from reelhive.config import Config
    from reelhive.core.service import Service

    try:
        out = Service(Config()).preview_scene(run_dir, scene)
    except (ValueError, FileNotFoundError, RuntimeError) as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(1) from e
    console.print(f"[green]Preview:[/green] {out}")


@app.command()
def undo(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="Run folder."),
    scene: int = typer.Option(None, "--scene", min=1, help="Restore this scene's previous version."),
    script: bool = typer.Option(False, "--script", help="Restore the script before its last regeneration."),
):
    """Undo the last regeneration (or applied suggestion) of a scene or the script."""
    from reelhive.config import Config
    from reelhive.core.service import Service

    if (scene is None) == (not script):
        console.print("[red]Pass exactly one of --scene N or --script.[/red]")
        raise typer.Exit(2)
    try:
        service = Service(Config.model_validate_json((run_dir / "config.json").read_text()))
        if script:
            service.undo_script(run_dir)
        else:
            service.undo_scene(run_dir, scene)
    except (ValueError, FileNotFoundError) as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(1) from e
    console.print("[green]Restored the previous version.[/green]")


def _platform(name: str) -> Platform:
    if name not in PLATFORM_NAMES:
        console.print(f"[red]Unknown platform {name}; choose from {', '.join(PLATFORM_NAMES)}.[/red]")
        raise typer.Exit(2)
    return name


@app.command()
def connect(
    platform: str = typer.Argument(..., help="youtube, linkedin, tiktok or instagram"),
    config_file: Path = typer.Option(None, "--config", exists=True),
):
    """Sign in to a platform to publish to it (opens the browser; uses your own developer app)."""
    from reelhive.publish.oauth import begin, redirect_uri
    from reelhive.publish.oauth import connect as sign_in

    settings = load_config(config_file).publishing
    name = _platform(platform)
    try:
        begin(name, settings)  # fails early when the app's credentials are missing
        console.print(f"Opening the browser to sign in. Redirect URI to register: {redirect_uri(settings)}")
        account = sign_in(name, settings)
    except Exception as e:
        console.print(f"[red]Sign-in failed:[/red] {e}")
        raise typer.Exit(1) from e
    console.print(f"[green]Connected {platform}:[/green] {account.name}")


@app.command()
def accounts(config_file: Path = typer.Option(None, "--config", exists=True)):
    """Show which platforms are set up and signed in."""
    import datetime as dt

    from reelhive.publish.oauth import redirect_uri
    from reelhive.publish.platforms import overview

    settings = load_config(config_file).publishing
    table = Table("Platform", "Developer app", "Signed in as", "Token expires")
    for row in overview(redirect_uri(settings)):
        account = row["account"]
        expires = account and account["expires_at"]
        table.add_row(
            row["title"],
            "[green]set[/green]" if row["configured"] else f"[yellow]set {' and '.join(row['env'])}[/yellow]",
            account["name"] if account else "[dim]not connected[/dim]",
            dt.datetime.fromtimestamp(expires).strftime("%Y-%m-%d") if expires else "—",
        )
    console.print(table)
    console.print(f"[dim]Redirect URI to register in each app: {redirect_uri(settings)}[/dim]")


@app.command()
def disconnect(platform: str = typer.Argument(..., help="youtube, linkedin, tiktok or instagram")):
    """Forget a platform's saved sign-in on this machine."""
    from reelhive.publish import accounts as saved

    removed = saved.remove(_platform(platform))
    console.print("[green]Signed out.[/green]" if removed else "[dim]Was not signed in.[/dim]")


@app.command()
def publish(
    run_dir: Path = typer.Argument(..., exists=True, file_okay=False, help="A finished run folder."),
    to: str = typer.Option(..., "--to", help="Comma-separated: youtube,linkedin,tiktok,instagram"),
    draft_only: bool = typer.Option(False, "--draft-only", help="Write the posts for review; post nothing."),
    yes: bool = typer.Option(False, "--yes", help="Post without asking (after reviewing publish/job.json)."),
    redraft: bool = typer.Option(False, "--redraft", help="Write new copy even if a draft exists."),
    config_file: Path = typer.Option(None, "--config", exists=True),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
):
    """Draft the posts for a finished video, show them, and publish after you confirm."""
    from reelhive.config import Config
    from reelhive.core.service import Service

    platforms = [_platform(p.strip()) for p in to.split(",") if p.strip()]
    run_config = Config.model_validate_json((run_dir / "config.json").read_text())
    service = Service(run_config.model_copy(update={"publishing": load_config(config_file).publishing}))
    try:
        job = service.publish_job(run_dir)
        if redraft or job is None or job.posts is None or set(job.platforms) != set(platforms):
            job = service.draft_posts(run_dir, platforms, on_event=_printer(verbose))
    except Exception as e:
        console.print(f"[red]Drafting failed:[/red] {e}")
        raise typer.Exit(1) from e
    for warning in job.warnings:
        console.print(f"[yellow]! {warning}[/yellow]")
    if job.status == "blocked":
        for failure in job.failures:
            console.print(f"[red]✗ {failure}[/red]")
        raise typer.Exit(1)
    assert job.posts
    for platform in job.platforms:
        console.rule(platform)
        console.print(yaml.safe_dump(getattr(job.posts, platform).model_dump(), sort_keys=False, allow_unicode=True))
    console.print(f"[dim]Edit the copy in {run_dir / 'publish' / 'job.json'} or in the studio before posting.[/dim]")
    if draft_only:
        return
    if not yes and not typer.confirm(f"Post this video publicly to {', '.join(job.platforms)} now?", default=False):
        console.print("Nothing was posted.")
        return
    try:
        job = service.publish(run_dir, on_event=_printer(verbose))
    except Exception as e:
        console.print(f"[red]Publishing failed:[/red] {e}")
        raise typer.Exit(1) from e
    for failure in job.failures:
        console.print(f"[red]✗ {failure}[/red]")
    console.print(f"Publishing: [bold]{job.status}[/bold]")
    if job.status not in ("published",):
        raise typer.Exit(1)
