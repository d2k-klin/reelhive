# Privacy and credit

ReelHive runs on your machine. This page lists what, if anything, leaves it, and how the ReelHive credit works.

## What leaves your machine

| Data | Leaves your machine? |
| --- | --- |
| Brief text, script, image filenames and captions, page titles | Yes, to your agent provider (Claude, Bedrock, OpenAI or GitHub Copilot); no, with Ollama |
| Product website text (when you give a website) | Yes, the research step sends the readable text of up to 10 pages to your agent provider; no, with Ollama |
| Text of a code repository (when you give a `repo`) | Yes, the research step sends the file tree and the text of up to 20 READMEs, docs and build manifests to your agent provider; no, with Ollama. Source code and hidden files such as `.env` are never read, and the repository's images stay local |
| Text of your documents (PDFs and decks) | Yes, the research step sends the page text to your agent provider; no, with Ollama. The page images stay local |
| Screenshots, and the layout regions measured on them | Screenshots no; region labels (the heading of each region) go with the page titles |
| Product data from the website (price, rating, reviews) | Yes, with the website text, when research runs |
| Product photos | Downloaded from the website's public addresses to the run folder; they don't leave your machine, unless `describe_images: true` |
| Your images | No, unless `describe_images: true` |
| Rendered frames | No, unless `frame_review: true`: then one still per shot goes to your review provider |
| Image prompts | Yes, to OpenAI, only when `generate` is on |
| Your video clips | No (a poster frame per clip only with `describe_images: true`) |
| Audio, video, login state | No, until you publish |
| The finished video, its subtitles and the post copy | Only when you publish, and only to the platforms you approve: straight from your machine to each platform under your account ([publishing.md](publishing.md)). The copy is drafted by your agent provider from the brief and narration |
| Publishing sign-ins (tokens) | No: kept in `~/.reelhive/accounts`, owner-only, sent only to the platform they belong to |

## Year in Review

[Recaps](year-in-review.md) analyze local Git history, committed site catalogs and dated publication files on your machine. Public GitHub URLs request commit history and, when activity is enabled, tags, releases and workflow counts. For local projects, hosted activity is opt-in. The installed GitHub CLI reads metadata from GitHub origins with your existing account. ReelHive stores the repository name and summary, never the CLI credentials. The reviewed highlights can contain commit subjects, project names and article titles. Review these and every screenshot before sharing. Studio reads committed images from the local projects you select, plus files from an optional screenshot folder and manual uploads. Studio enables missing screenshot capture for repository reviews by default. This can contact public product links, GitHub and declared project homepages. For local-only analysis, use local repositories and disable capture, hosted activity and the AI director. Live captures use a fresh browser without sign-in state. The browser blocks cross-origin requests and masks text fields. Check all visible content before sharing. Capture never starts the selected project or executes scripts in a sample report. The preview cache uses a hashed lookup with a 24-hour lifetime. Source checks remain in the plan and stay off screen. Local Chromium rasterizes linked SVG icons in offline image mode. Normalized WebP files persist under `runs/.recap-media/` for reuse across edits. Removing that cache breaks image previews and new renders of plans that refer to it. Completed runs have their own copies in `visuals/recap/`. Local speech may download Kokoro weights or voices on first use. Publishing remains a separate opt-in workflow.

**Use AI creative director** starts on when a script model is configured. Check the displayed provider before choosing **Review highlights**. To avoid a model request, clear the checkbox, use `--no-director` in the CLI or send `"creative_director": false` to the analysis API. These controls are independent of screenshot capture and GitHub statistics.

When enabled, analysis (including CLI preview) sends the project name, year, creative focus, proposed card text (including selected commit subjects, publication titles, metrics and personal highlights), and numbered image references to the selected script model. Remove private details from source text first. The request excludes raw files, repository locations, GitHub credentials, image bytes, cache keys and source diagnostics. Provider terms and costs apply. A failed request can still reach the provider before ReelHive falls back to the local template. Only the reviewed plan is needed to render, including its director status and selected cover. Speech synthesis remains local.

Year in Review defaults to no visible credit and no Mr.D metadata. Select **Include the Mr.D end credit** or use `--mr-d` to include both. The global disable switch takes precedence.

## The ReelHive credit for standard videos

A standard video ends with a short **Made with ReelHive by Mr.D** card (`credit: end`), or carries a small corner badge (`credit: corner`). To turn the visible credit off:

```bash
REELHIVE_DISABLE_CREDIT=true uv run reelhive run brief.yaml
```

Standard videos always include the invisible MP4 metadata tag.
