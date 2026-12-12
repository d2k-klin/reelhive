# `renderer/src/themes`

**Overview.** Colors and fonts. Templates never hardcode a color; they ask for the current theme, which is the default palette overridden by the spec's `theme` (from the brief's theme, brand colors and logo).

## What's here

| File | What it is |
| --- | --- |
| [`default.ts`](default.ts) | `theme` (background, surface, text, muted, accent, font) and `currentTheme()`, which merges the spec's theme over it. |

The Python resolver builds the initial theme, then `visuals/palette.py` uses the resolved media to pick one palette for all shots. Explicit brand colors take priority. [`contrast.ts`](contrast.ts) adjusts the ink used on backgrounds, surfaces and buttons for readability.

## Extending

A new named theme starts in Python: add the value to `Brief.theme` and set its colors in `theme_for()`. The renderer needs no change unless the theme adds a new kind of value (a second font, say). Then add the key here, add it to `Theme` in `scene_spec.py`, and run `make schema`.
