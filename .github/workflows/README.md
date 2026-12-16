# `.github/workflows`

**Overview.** CI, manual checks and releases. (The rest of `.github/` holds the issue and PR templates, Dependabot and CODEOWNERS; there is deliberately no `.github/README.md`, because GitHub would show it instead of the main README.)

## What's here

| Workflow | When | What |
| --- | --- | --- |
| [`ci.yml`](ci.yml) | pull requests or manual dispatch | One job runs lint, type checks, the Studio build, Python tests with 85% coverage, renderer and Studio tests and browser accessibility checks. PRs use Python 3.12. Choose 3.11 or 3.12 for a manual run. |
| [`nightly.yml`](nightly.yml) | manual only | Slow local speech and video rendering tests |
| [`release.yml`](release.yml) | a `v*` tag | checks the package version, builds the wheel and verifies the commit is on `main` before publishing a GitHub Release with release notes, the wheel and `assets/demo/demo.mp4`. No PyPI or npm. |

## Rules

- Merge the release into `main` first. Tag the merged commit on `main`. The [release notes step](../../scripts/extract-changelog.sh) stops publication if GitHub cannot confirm that `main` contains the commit.
- Pin third-party actions to a full commit SHA with the version in a comment (Dependabot keeps them fresh).
- Default to `permissions: contents: read`, and widen per job only when needed (`release.yml` needs `contents: write`).
- Use fake model providers in Actions. [Live evaluations](../../evals/README.md) run locally on request.
- CI cancels superseded runs and limits a job to ten minutes. Merges do not start a duplicate run. Use manual dispatch to check direct pushes.

## Extending

Use `make lint` and `make test` for fast checks and the manual workflow for slow, credential-free rendering tests.
