"""Resolve sources in plan order; product UI never reaches a generator."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from PIL import Image

from reelhive.core.context import RunContext
from reelhive.schemas.brief import Generate, Images
from reelhive.schemas.scene_spec import Focus, HookScene, HookText, Theme, VisualAsset
from reelhive.visuals import capture, clips, documents, provided
from reelhive.visuals.palette import palette

# ponytail: one floor for every format. Templates draw an image on a card, not across the frame, so a square
# packshot is fine in 9:16; how large it is really drawn is measured by the review's sharpness gate.
MINIMUM_SIZE = {"16:9": (720, 720), "9:16": (720, 720), "1:1": (720, 720)}
GENERATION_SIZE = {"16:9": "1536x1024", "9:16": "1024x1536", "1:1": "1024x1024"}


def local_asset(run_dir: Path, name: str) -> Path:
    path = (run_dir / name).resolve()
    if not path.is_relative_to(run_dir.resolve()):
        raise ValueError("visual file must be inside the run folder")
    return path


def image_ok(path: Path, format: str) -> bool:
    try:
        with Image.open(path) as image:
            w, h = MINIMUM_SIZE[format]
            valid = image.width >= w and image.height >= h
            image.verify()
            return valid
    except (OSError, ValueError):
        return False


def visual_ok(run_dir: Path, visual: VisualAsset, format: str) -> bool:
    """The scene's visual exists inside the run folder and is sharp enough: an image at the format's minimum size,
    or a playable clip with its short side at least clips.MIN_SHORT_SIDE."""
    try:
        path = local_asset(run_dir, visual.file)
        if visual.media == "image":
            return image_ok(path, format)
        return path.is_file() and clips.sharp_enough(clips.inspect(path))
    except (OSError, ValueError):
        return False


def provided_clip(ctx: RunContext, scene_index: int, name: str) -> VisualAsset | None:
    """The planner's clip, normalized into the run folder; None (with a note) when it can't be used."""
    entry = provided.clip(ctx.visual_catalog, name)
    if entry is None:
        ctx.events.emit("node.task", node="visuals", task=f"Scene {scene_index}: clip {name} is not in the catalog")
        return None
    dest = ctx.path("visuals", "clips", f"scene_{scene_index:02d}.mp4")
    try:
        info = clips.normalize(Path(entry["file"]), dest, ctx.brief.format)
    except clips.ClipError as e:
        ctx.events.emit("node.task", node="visuals", task=f"Scene {scene_index}: {e}")
        return None
    if not clips.sharp_enough(info):
        ctx.events.emit(
            "node.task",
            node="visuals",
            task=f"Scene {scene_index}: clip {name} is {info['width']}x{info['height']}, below "
            f"{clips.MIN_SHORT_SIDE}px on its short side",
        )
        return None
    return VisualAsset(source="provided", media="video", file=str(dest.relative_to(ctx.run_dir)), **info)


def focus_for(ctx: RunContext, route: str, region: str | None, measured: list[dict], image: Path) -> Focus | None:
    """The planner's region (an id from discovery) found again among the regions measured at capture time.

    Ids come from discovery and labels identify the element, so the box always matches this screenshot even
    when lazy content moved the page between discovery and capture."""
    if not region:
        return None
    page = next((e for e in ctx.visual_catalog if e.get("route") == route), {})
    label = next((r["label"] for r in page.get("regions", []) if r["id"] == region), None)
    found = next((r for r in measured if r["label"] == label), None) if label else None
    if not found:
        ctx.events.emit("node.task", node="visuals", task=f"Region {region} not found on {route}; showing the page")
        return None
    with Image.open(image) as picture:
        width, height = picture.size
    x, y, w, h = found["box"]
    left, top = min(max(x / width, 0.0), 1.0), min(max(y / height, 0.0), 1.0)
    return Focus(
        x=left,
        y=top,
        width=max(min(w / width, 1.0 - left), 1 / width),
        height=max(min(h / height, 1.0 - top), 1 / height),
        label=found["label"][:120],
    )


def catalog(ctx: RunContext) -> list[dict[str, Any]]:
    options = ctx.brief.visuals
    entries = []
    if options.source in ("auto", "images") and isinstance(options.images, Images):
        entries += provided.catalog(options.images, ctx.run_dir / "visuals" / "posters")
    # Saved by `research`: photos from the website's product data, and the repository's own images
    for saved in (ctx.run_dir / "visuals" / "product", ctx.run_dir / "visuals" / "repo"):
        if options.source in ("auto", "images") and (saved / "captions.yaml").exists():
            entries += provided.catalog(Images(dir=str(saved)))
    if options.source in ("auto", "images") and ctx.brief.documents:
        try:
            pages = documents.pages(ctx.brief.documents, ctx.run_dir / "documents")
            entries += [{k: v for k, v in page.items() if k != "text"} for page in pages]
        except Exception as e:
            ctx.events.emit("node.task", node="scenes", task=f"Document pages unavailable: {e}")
    if options.source in ("auto", "screenshots") and options.screenshots:
        try:
            pages = capture.discover(options.screenshots, ctx.brief.format)
            style_file = ctx.run_dir / "site-style.json"
            if ctx.brief.website_style and not style_file.exists() and pages and pages[0].get("site_style"):
                style_file.write_text(json.dumps(pages[0]["site_style"]))
            entries += [{k: v for k, v in p.items() if k != "site_style"} for p in pages]
        except Exception as e:
            ctx.events.emit("node.task", node="scenes", task=f"Screenshot discovery unavailable: {e}")
    return entries


def theme_for(ctx: RunContext) -> Theme:
    logo = None
    if ctx.brief.brand.logo:
        source = Path(ctx.brief.brand.logo)
        with Image.open(source) as img:
            img.verify()
        dest = ctx.path("visuals", "brand" + source.suffix.lower())
        shutil.copyfile(source, dest)
        logo = str(dest.relative_to(ctx.run_dir))
    return palette(ctx.brief, ctx.run_dir, logo, [])


def resolved_theme(ctx: RunContext) -> Theme:
    """Use only the selected run-local visuals, including the catalog posters of selected clips."""
    assert ctx.spec
    media = []
    for scene in ctx.spec.scenes:
        visual = scene.visual
        if not visual:
            continue
        if visual.media == "video":
            entry = provided.clip(ctx.visual_catalog, scene.visual_request.clip or "")
            if entry and entry.get("poster"):
                media.append(local_asset(ctx.run_dir, entry["poster"]))
        else:
            media.append(local_asset(ctx.run_dir, visual.file))
    return palette(ctx.brief, ctx.run_dir, ctx.spec.theme.logo, media)


def resolve(ctx: RunContext, generator=None) -> None:
    assert ctx.spec
    generator = generator or ctx.image_generator
    options = ctx.brief.visuals
    generation = options.generate if isinstance(options.generate, Generate) else None
    cache_path = ctx.path("visuals", "generated.json")
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    for position, scene in enumerate(ctx.spec.scenes):
        request = scene.visual_request
        if request.kind == "none" or options.source == "none":
            scene.visual = None
        elif scene.visual and (request.kind != "product_ui" or scene.visual.source != "generated"):
            if visual_ok(ctx.run_dir, scene.visual, ctx.brief.format):
                continue
            scene.visual = None
        else:
            scene.visual = None
        if request.kind != "none" and options.source != "none" and scene.visual is None:
            if options.source in ("auto", "images") and request.clip:
                scene.visual = provided_clip(ctx, scene.index, request.clip)
            if scene.visual is None and options.source in ("auto", "images"):
                entry = provided.match(ctx.visual_catalog, request.image, scene.narration + " " + scene.text.headline)
                if entry and image_ok(Path(entry["file"]), ctx.brief.format):
                    dest = ctx.path("visuals", f"scene_{scene.index:02d}_provided{Path(entry['file']).suffix.lower()}")
                    provided.copy_upright(Path(entry["file"]), dest)
                    scene.visual = VisualAsset(source="provided", file=str(dest.relative_to(ctx.run_dir)))
            if (
                scene.visual is None
                and request.kind == "product_ui"
                and options.source in ("auto", "screenshots")
                and options.screenshots
            ):
                routes = [e["route"] for e in ctx.visual_catalog if "route" in e]
                route = request.route or (routes[0] if routes else options.screenshots.url)
                dest = ctx.path("visuals", f"scene_{scene.index:02d}_screenshot.png")
                try:
                    target = capture.same_origin(options.screenshots.url, route)
                    allowed = routes or [
                        capture.same_origin(options.screenshots.url, r)
                        for r in (options.screenshots.routes or [options.screenshots.url])
                    ]
                    if target not in [capture.same_origin(options.screenshots.url, r) for r in allowed]:
                        raise ValueError("requested route is not in the screenshot catalog")
                    measured = capture.capture(options.screenshots, ctx.brief.format, target, dest)
                    if image_ok(dest, ctx.brief.format):
                        scene.visual = VisualAsset(
                            source="screenshot",
                            file=str(dest.relative_to(ctx.run_dir)),
                            frame=options.screenshots.frame,
                            focus=focus_for(ctx, target, request.region, measured, dest),
                        )
                except Exception as e:
                    ctx.events.emit(
                        "node.task", node="visuals", task=f"Scene {scene.index}: screenshot unavailable: {e}"
                    )
            if (
                scene.visual is None
                and request.kind == "concept"
                and options.source in ("auto", "generate")
                and generation
                and request.prompt
            ):
                prompt = (
                    f"{request.prompt}\nStyle: {generation.style}\n"
                    f"Brand colors: {', '.join(ctx.brief.brand.colors)}\n"
                    "Concept illustration only. No product interface or screenshot."
                )
                settings = ctx.config.image_generation
                key = hashlib.sha256(
                    json.dumps(
                        [prompt, GENERATION_SIZE[ctx.brief.format], settings.model if settings else None]
                    ).encode()
                ).hexdigest()
                dest = ctx.path("visuals", f"gen_{key}.png")
                if not image_ok(dest, ctx.brief.format) and key not in cache and len(cache) < generation.max_images:
                    # Record attempts before a paid call, including failures, to keep the cap strict.
                    cache[key] = {"status": "attempted"}
                    cache_path.write_text(json.dumps(cache, indent=2))
                    try:
                        if generator is None:
                            if settings is None:
                                raise ValueError("set config.yaml image_generation.model to enable generation")
                            from reelhive.visuals.generators.openai import OpenAIImageGenerator

                            generator = OpenAIImageGenerator(settings)
                        usage = generator.generate(prompt, GENERATION_SIZE[ctx.brief.format], dest)
                        cache[key] = {"status": "completed", **usage}
                        cache_path.write_text(json.dumps(cache, indent=2))
                        ctx.events.emit(
                            "node.task",
                            node="visuals",
                            task=f"Generated image for scene {scene.index}",
                            image_count=len(cache),
                            **usage,
                        )
                    except Exception as e:
                        ctx.events.emit(
                            "node.task", node="visuals", task=f"Scene {scene.index}: generation unavailable: {e}"
                        )
                if image_ok(dest, ctx.brief.format):
                    scene.visual = VisualAsset(source="generated", file=str(dest.relative_to(ctx.run_dir)))
        if scene.visual is None and scene.template in ("image-full", "screenshot-pan"):
            ctx.spec.scenes[position] = HookScene(
                **{
                    **scene.model_dump(exclude={"template", "text"}),
                    "text": HookText(headline=scene.text.headline, subline=scene.text.subline),
                }
            )
            ctx.events.emit("node.task", node="visuals", task=f"Scene {scene.index}: using text fallback")
        elif scene.visual:
            ctx.events.emit("node.task", node="visuals", task=f"Scene {scene.index}: {scene.visual.source}")

    ctx.spec.theme = resolved_theme(ctx)
