# Local evaluation baselines

`copilot-core.json` contains aggregate results for the 24 core briefs. Both generation and judging used GitHub Copilot with the [evaluation model settings](../copilot.yaml) on December 16, 2026. The reference used the original music prompt from [v0.20.0](https://github.com/d2k-klin/reelhive/blob/v0.20.0/src/reelhive/agents/prompts/music_director.md). The optional quick-action metrics are empty because the Copilot generator does not offer suggestions.

Run `make eval-gate` to compare a local run against this file. To refresh the reference, use `make eval-baseline` on a reviewed revision and document the new model and revision here. Both commands consume Copilot quota. GitHub Actions uses only fake providers.
