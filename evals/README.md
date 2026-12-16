# Evals

Tests check that the code works. Evals check that the **videos are good**, and let you compare providers.

An eval run sends every brief of a set through the real draft and production graphs, in **spec-only mode**:

- the agents (script, scenes, music, critic, fix) are the real ones, on the provider you choose;
- TTS is a silent stand-in sized to Kokoro's measured rate (161 wpm), so timing and pace are realistic;
- nothing is rendered: the run stops at `spec.json`, the render contract;
- no images are generated: prompts are recorded and judged, and a placeholder takes the image's place;
- screenshot briefs point at a small fixture site (`datasets/site/`) served on 127.0.0.1.

So a full run costs only the LLM calls.

## Run locally with GitHub Copilot

Run `uv sync --all-extras --frozen` and `uv run playwright install chromium` from the checkout. Sign in to Copilot and check access with `uv run reelhive models --provider copilot`. These commands use Copilot quota when you run them. GitHub Actions uses test doubles and never runs live evaluations. They do not require a separate Anthropic key.

```bash
make eval-smoke       # five briefs with Copilot as generator and judge
make eval-gate        # all 24 briefs compared with the checked-in Copilot baseline
```

Both commands use [copilot.yaml](copilot.yaml) to keep the model consistent across machines. The model runs through the GitHub Copilot SDK. The judge receives the fixed rubric and evaluated text in a separate session. Its only tool submits validated scores. Quick-action suggestions are currently generated only for Strands providers, so those rows are empty for Copilot runs.

### Use your own settings

```bash
uv run reelhive eval --set smoke                            # use the provider in config.yaml
uv run reelhive eval --providers copilot --judge copilot   # use your saved Copilot tiers
uv run reelhive eval --providers openai,ollama --judge copilot
uv run reelhive eval --providers ollama --judge none       # deterministic metrics only
```

When comparing providers, each generates its own briefs without Studio node or tier overrides. The first provider judges all outputs by default. Override it with `--judge`. Each selected provider must have its model IDs configured.

Each run writes `evals/reports/<timestamp>_<set>/` with `report.md`, `report.html` and `results.json` (every run's scores, its run folder, and any error). Reports are gitignored.

| Option | Default | Meaning |
| --- | --- | --- |
| `--providers` | configured provider | Comma-separated providers to compare |
| `--set` | `core` | `core` (all 24 briefs) or `smoke` (5 briefs) |
| `--judge` | first provider | Provider whose strong model judges every provider's output, or `none` |
| `--baseline` | – | Fail (exit 1) on a regression of more than 5% |
| `--save-baseline` | – | Write this run's aggregates as a baseline |
| `--concurrency` | `4` | Briefs evaluated at once |

## Reading a report

One table, one row per metric, one column per provider.

**Deterministic metrics** (no LLM; the critic's hard checks as scores, in `metrics/deterministic.py`):

| Metric | What it means |
| --- | --- |
| Reached render | The run passed the hard checks (directly or after one `fix`) and produced a spec |
| Schema valid on first try | No agent needed the extra repair round for invalid structured output |
| Fix iterations | How often the `fix` path ran (0 or 1 per brief) |
| Duration within ±5%, duration error | Final spec length against the brief's target |
| Feature coverage | Share of the brief's features covered by a scene |
| Pace 130-170 wpm | Narration density over the video's length |
| No text overflow | Every scene's on-screen text fits its template |
| Visual coverage | Share of scenes that asked for a visual and got one, when the brief has a source |
| Generated images in product UI | Must be 0; generated images never stand in for the user's product |
| Images, tokens, wall time | Per brief, plus seconds and tokens per node |

**Judge metrics** (1-5, fixed rubrics in `rubrics/`): hook, clarity, audience fit, storyline adherence and call to action for the script; relevance, style consistency and "no product UI" for image prompts.

## Optional local comparison

`make eval-gate` compares the core set against the [Copilot baseline](baselines/README.md). A relative drop over 5% on any gated metric, a missing previously scored metric or generated product UI fails the comparison. Generation or judging errors fail the command before it can save a baseline. Inspect `results.json` for individual failures.

Use `make eval-baseline` on a reviewed reference revision to capture a new baseline. Check the report before committing the file and explain any intentional change in the PR. Keep the same model for both sides of a comparison.

For a check without model usage, run `uv run --all-extras pytest tests/unit/test_evals.py tests/integration/test_eval_run.py`. These tests use fake providers and a local fixture site.

## Adding briefs

Add a YAML file to `datasets/briefs/` and its name to `datasets/sets.yaml`. Briefs are ordinary ReelHive briefs; `${SITE}` and `${DATASET}` are filled in at run time. Keep the dataset at 20-30 briefs that cover technical and non-technical audiences, 15 s to 3 min, all three formats, 1 to 8 features, tricky closings (URLs, numbers) and every visual source combination. Changing the dataset changes the baseline, so refresh it in the same PR.
