"""One palette for the whole edit, sampled locally from the media that made the cut."""

from __future__ import annotations

from collections import Counter
from colorsys import rgb_to_hsv
from pathlib import Path
from statistics import median
from typing import cast

from PIL import Image

from reelhive.schemas.brief import Brief
from reelhive.schemas.scene_spec import Theme
from reelhive.visuals.site_style import SiteStyle


def mix(a: str, b: str, fraction: float) -> str:
    channels = zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]), strict=True)
    return "#" + bytes(round(x + (y - x) * fraction) for x, y in channels).hex()


def sample(path: Path) -> tuple[float, str | None] | None:
    """Estimate brightness and a characteristic color. Keep tiny saturated UI controls sharp."""
    try:
        with Image.open(path) as image:
            pixels = image.resize((128, 128), Image.Resampling.NEAREST).convert("RGBA")
    except (OSError, ValueError, Image.DecompressionBombError):
        return None

    # Group neighboring shades so gradients don't lose to a flat patch. Ignore transparent padding,
    # near-neutral pixels and shadows. Chroma weighting favors the button over its tinted background.
    hues: Counter[int] = Counter()
    swatches: dict[int, tuple[float, str]] = {}
    total = light = 0
    histogram = cast(list[tuple[int, tuple[int, int, int, int]]], pixels.getcolors(128 * 128))
    for count, (r, g, b, alpha) in histogram:
        if alpha < 160:
            continue
        total += count
        light += count * (3 * r + 6 * g + b)
        chroma = max(r, g, b) - min(r, g, b)
        if chroma < 34 or max(r, g, b) < 80:
            continue
        hue = round(rgb_to_hsv(r, g, b)[0] * 24) % 24
        weight = count * chroma**2
        hues[hue] += weight
        swatches[hue] = max(swatches.get(hue, (0, "")), (weight, f"#{r:02x}{g:02x}{b:02x}"))
    if not total:
        return None
    accent = None
    if hues:
        hue, score = hues.most_common(1)[0]
        if score >= total * 16:  # discard isolated noise
            accent = swatches[hue][1]
    return light / (10 * total), accent


def palette(brief: Brief, run_dir: Path, logo: str | None, media: list[Path]) -> Theme:
    """Explicit colors win. Each selected shot gets one vote, regardless of resolution."""
    colors = brief.brand.colors
    theme = Theme(logo=logo, directing_style=brief.directing_style)
    if brief.directing_style == "documentary":
        theme.typography, theme.heading_weight, theme.rounding = "serif", 700, 0.05
    elif brief.directing_style == "minimal":
        theme.heading_weight, theme.rounding = 650, 0.12
    elif brief.directing_style == "saas_launch":
        theme.heading_weight, theme.rounding = 850, 0.5
    elif brief.directing_style == "cinematic":
        theme.heading_weight, theme.rounding = 700, 0.08
    site = None
    saved = run_dir / "site-style.json"
    if brief.website_style and saved.is_file():
        try:
            site = SiteStyle.model_validate_json(saved.read_text())
        except (ValueError, OSError):
            pass
    if site:
        theme.typography, theme.heading_weight, theme.rounding = site.typography, site.heading_weight, site.rounding
    dark = brief.theme == "dark"
    if dark:
        theme.background, theme.surface = "#050505", "#171717"
    samples = [s for path in media if (s := sample(path))] if not colors else []
    mark = (run_dir / logo).resolve() if logo else None
    brand = sample(mark) if mark and mark.is_relative_to(run_dir.resolve()) and not colors else None
    accents = [color for _, color in samples if color]
    if colors:
        theme.accent = colors[0]
    elif brand and brand[1]:
        theme.accent = brand[1]
    elif site and site.accent:
        theme.accent = site.accent
    elif accents:
        # Prefer a hue repeated across the edit over a single colorful outlier.
        buckets = [round(rgb_to_hsv(*bytes.fromhex(c[1:]))[0] * 12) % 12 for c in accents]
        winner = Counter(buckets).most_common(1)[0][0]
        theme.accent = accents[buckets.index(winner)]
    elif samples or brand or site:
        theme.accent = "#9ca3af"
    else:
        return theme

    if len(colors) >= 2:
        theme.background = colors[1]
    elif not dark and site and site.background:
        theme.background = site.background
    elif not dark:
        light = bool(samples) and median(value for value, _ in samples) >= 165
        # A near-black or white logo needs the opposite canvas, especially on title and closing shots.
        if brand and (brand[0] < 65 or brand[0] > 210):
            light = brand[0] < 65
        theme.background = mix("#ffffff" if light else "#0a0c10", theme.accent, 0.065)
    r, g, b = bytes.fromhex(theme.background[1:])
    light_bg = 3 * r + 6 * g + b >= 1400
    theme.text = colors[2] if len(colors) == 3 else "#101318" if light_bg else "#f8fafc"
    if not colors and not dark and site and site.text and site.background:
        theme.text = site.text
    theme.surface = mix(theme.background, theme.text, 0.055)
    theme.muted = mix(theme.background, theme.text, 0.74)
    return theme
