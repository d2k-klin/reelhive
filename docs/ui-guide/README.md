# `docs/ui-guide`

**Overview.** Screenshots used by the illustrated studio guide, [`../ui-guide.md`](../ui-guide.md). They are documentation only; the app never loads them.

| File | Shows |
| --- | --- |
| `01-new-video.png` | The New video screen (the brief form) |
| `02-visual-sources.png` | Choosing screenshots, your images or generation |
| `03-runs.png` | Run history |
| `04-scene-editor.png` | Directing scenes at `high`, with the live preview |
| `05-settings.png` | Providers and settings |
| `06-contextual-help.png` | Focused explanation beside an unfamiliar control |
| `07-production-progress.png` | Compact run heading and responsive production stages |
| `08-year-in-review.png` | Year Wrapped sources, configured director and creative focus |

## Updating

Retake a screenshot when its screen changes visibly: run `reelhive ui`, use either theme at 1440×1000, and keep the same file name so the guide's links keep working. Keep each PNG under about 200 KB.

Use a throwaway workspace with sample content. For run history, use the fake-agent server (`ui/tests/e2e/serve.py --fake`). For Year in Review, configure a script model and capture the form before submitting it. Keep credentials and private run files out of screenshots.
