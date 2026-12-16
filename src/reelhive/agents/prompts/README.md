# `agents/prompts`

**Overview.** The system prompts, one Markdown file per agent, loaded by name with `load_prompt("<name>")`. They are versioned with the code because a prompt is behaviour: changing one changes the videos.

## What's here

| File | Used by |
| --- | --- |
| [`researcher.md`](researcher.md) | `research`: product notes from the website (facts and names only, no copy) |
| [`script_writer.md`](script_writer.md) | `script`: turn rough notes and research into a story; notes told via `covers`; closing polished |
| [`scene_planner.md`](scene_planner.md) | `scenes`: template choice, on-screen text, visual requests |
| [`music_director.md`](music_director.md) | `music`: mood and tempo |
| [`sound_designer.md`](sound_designer.md) | `sound`: a few sound effects on the reviewed cut, or none |
| [`reviewer.md`](reviewer.md) | `review`: the vision review of one settled frame per shot (opt-in) |
| [`critic.md`](critic.md) | `critic`: the 1-5 rubric review after the hard checks pass |
| [`fixer.md`](fixer.md) | `fix`, and the extra repair turn for invalid structured output |
| [`suggester.md`](suggester.md) | `suggest` (M6): quick-action buttons |

The per-run facts (brief, beats, limits, target word count, failures) are added by each agent's `build_prompt`; these files hold the stable instructions.

## Changing a prompt

1. Edit the file. Keep instructions concrete and say how to use the output tool.
2. Run `make test` with fake providers, as CI does.
3. For an optional live comparison, run `make eval-gate` locally. This uses Copilot quota. Review any regression over 5% and explain intentional changes in the PR.

See [local evaluation](../../../../evals/README.md) for the model configuration and baseline.
