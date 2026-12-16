# `evals/rubrics`

**Overview.** The fixed instructions the LLM judge scores with. They have explicit anchors for 1, 3 and 5, so scores mean the same thing from run to run and provider to provider.

## What's here

| File | Judges |
| --- | --- |
| [`script.md`](script.md) | The script: hook, clarity, audience fit, storyline adherence, call to action |
| [`suggestions.md`](suggestions.md) | M6 quick actions: specific, label fidelity, variety, safe |
| [`image-prompts.md`](image-prompts.md) | Concept image prompts: relevance to the scene, style consistency, and no product UI |

## Changing a rubric

Changing a rubric can shift every score. Keep anchors concrete and observable, such as “the opening sentence names a tension the audience recognises.” CI uses fake providers. When comparing scores locally, use the same rubric on both revisions and document the reason for any [baseline update](../baselines/README.md).
