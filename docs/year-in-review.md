# Year in Review

Create a **Year Wrapped** video from up to ten Git projects, eight personal highlights, or a mix of both. For example, combine an app repository, a blog and a note about a community event. ReelHive turns the year’s activity into a draft you can review before rendering.

**Before you analyze private work**, check **Use AI creative director**. A configured script model receives the proposed card text by default, even for a preview. Uncheck the box or use `--no-director` to keep that text local. [See exactly what is shared](privacy.md#year-in-review).

New reviews start with **Showcase** in landscape (16:9). It pairs warm white and lime type with real project imagery. On square and portrait videos, galleries move below the title. Choose **Classic** for colorful text posters. Mr.D credits are optional in both templates.

## Make a recap

In Studio, open **Year in Review**. Add full paths to local Git checkouts or public GitHub repository URLs, one per line. A project name is optional. For a non-code story, enter just your personal highlights. You can also mix both sources.

For example, enter “Hosted our first workshop” and “Published our onboarding guide” on separate lines. If the director is on, add an optional **Creative focus** such as “Thank the people who taught us how to welcome newcomers.”

![Year in Review with a configured model and creative focus](ui-guide/08-year-in-review.png)

Choose **Review highlights**. Open **Source checks** for previews, missing data and hosted statistics. Use the up and down arrows to order the story. Remove any thumbnail with its × button and use **Add image** to attach PNG, JPEG or WebP stills to a moment. Place extra images on their own highlight if a monthly chart occupies the frame. The director can choose the cover images. Otherwise ReelHive samples the remaining images automatically.

Preview a **Background music** track or select **No music**. The default is *Feel Good*, a relaxed beat that leaves room for narration. For a celebratory ending, try *Happy Moments* with orchestral piano. Choose *Bright Eyes* for piano and whistling or *Catchy Swing* for a playful beat. Under **More from the library**, try *City Sunshine* for corporate pop or *Exploration Theme* for subtle piano and synth. The [library](../assets/music/README.md) lists artists and sources.

Studio starts with **Motivational narrator** enabled. Change the voice, rewrite the opening, chapter and closing notes, or leave any note blank for a pause. Each spoken line can have up to 120 characters. Scenes expand to fit the recorded voice and the export includes selectable subtitles. First use may download Kokoro model and voice files. Disable narration and choose **No music** for a silent export.

Edit the thank-you and toast before creating the video. Check commit subjects and publication titles for private information. Edit or remove individual moments, add your own, then select portrait, square or landscape. Turn on the Mr.D credit if you want it. **Create year in review** sends the approved list to Runs. To make another cut, open that run and choose **Edit highlights and make a new video**. No repository access is needed for this step.

The CLI supports the same sources. Preview prints the proposed story. Remove `--preview` to render.

```bash
uv run reelhive recap --project "Studio" --year 2026 \
  --repo ~/projects/website --repo ~/projects/app --capture --github-stats \
  --highlight "Held our first community workshop" --music happy-moments.mp3 --narrate --preview

uv run reelhive recap --project "Design team" --format 16:9 --mr-d \
  --highlight "Welcomed three new designers" --highlight "Published our design system"
```

By default the year is the current UTC year and the format is 16:9. Add up to ten repositories and eight highlights of up to 80 characters each. Use `--no-milestones` to skip automatic Git milestones and `--no-portfolio` to skip homepage and publication discovery. Choose a bundled filename with `--music`, or use `--music none`. CLI narration is opt-in with `--narrate` and `--voice af_heart` (see `reelhive voices`). Use `--template classic` for text posters. Neither template requires an AI provider key.

## Optional AI creative director

ReelHive checks **Settings** for a Script override, then the Strong tier, then the default provider. It uses that provider’s saved Strong model. A fresh install’s example model names alone leave the template selected. Checking the setting makes no model request.

| What you want | Studio | CLI | Analysis API |
| --- | --- | --- | --- |
| Use AI when a script model is configured | Leave the initial selection unchanged | Omit both director flags | Omit `creative_director` or send `null` |
| Plan locally without contacting the model | Clear **Use AI creative director** | `--no-director` | `"creative_director": false` |
| Explicitly request an AI draft | Select **Use AI creative director** | `--director` | `"creative_director": true` |

**Creative focus** is optional. Try “Thank our volunteers, open with the accessibility improvements and end with what we learned.”

The director runs after analysis and before review. It orders the cards, chooses a cover from numbered images, and writes the opening, selected voice lines, thank-you and toast. It can infer what an image represents from its card, but it never sees the image itself. Select **Use automatic cover selection** to restore the sampled collage. Removed images cannot reappear on the cover.

The model can only refer to existing cards. ReelHive requires every card exactly once, including personal highlights. It copies the original headlines, statistics, charts and media from the analyzed snapshot. Generated copy must be qualitative. ReelHive rejects numeric characters and common English quantity claims in generated lines. Review the wording and your own highlights for accuracy. Manual edits are yours and are not independently verified.

If a provider is unavailable, the request times out or the draft fails validation, the review shows a notice and the original template remains available. Rendering and reusing a reviewed snapshot do not call the director again. A new analysis with the director enabled requests a new draft. If you see a fallback notice, you can continue with the local draft or check the provider in **Settings** and select **Back to sources** to try again.

```bash
uv run reelhive recap --repo . --director --narrate --preview \
  --direction "Celebrate contributors and end with a wish for the community"
```

The CLI option `--direction` requests an AI draft even when you omit `--director`. An explicit `--no-director` always wins. To preview a local repository without sending text to the model, run the following command.

```bash
uv run reelhive recap --repo . --no-director --preview
```

For API clients, `GET /api/recaps/director` returns the configured provider and model label or `null`. Submit the sources to `POST /api/recaps/analyze`. The optional `direction` field accepts up to 240 characters. Check `director_status` for the selected model or a fallback notice, and `cover_images` for the chosen images. Submit the reviewed plan to `POST /api/recaps` to render.

## Screenshot setup

**Capture missing screenshots with Playwright** starts enabled in Studio when you enter repositories. For local-only analysis, use local repositories and turn off capture, hosted activity and the AI director. The CLI enables capture with `--capture`, `--site-url` or `--product-url`. The API uses the `capture` flag.

1. ReelHive looks for matching screenshots in the selected projects and extra screenshot folder. An icon alone still leaves room for a screenshot.
2. For a local portfolio, ReelHive reads links attached to product headings or cards. Use **Public project website** for the base URL of a single project with relative links. Standalone projects can declare a canonical homepage in HTML, `homepage` in package.json or `[project.urls].Homepage` in pyproject.toml.
3. For a more useful view, add **Direct demo links** by product or repository name, one per line. For example, `Atlas=https://play.example.com/` opens the game directly. These links supply missing screenshots. Committed captures take priority.
4. Public GitHub projects can supply screenshots, documentation images, a sample HTML report or a homepage. Static reports such as `examples/sample-report.html` are rendered offline without JavaScript. ReelHive never installs dependencies, starts the project or signs in to the app.
5. Open **Source checks** in review for results and gaps. Live shots show the current public page, even in a historical review. The browser uses a fresh 1440 × 900 guest session and stays on the page’s origin. Use direct HTTPS links without credentials, query strings or fragments. Access gates, missing assets and unreachable pages can prevent capture. Add a still manually if necessary.

ReelHive starts at most 16 lookups per analysis and stops starting new ones after 90 seconds. Successful previews are reused for 24 hours. An existing approved plan always renders from its saved images.

```bash
uv run reelhive recap --repo ~/projects/studio --year 2026 --capture \
  --site-url https://studio.example --product-url "Atlas=https://play.example.com/" \
  --github-stats --preview
```

## Where images come from

- Studio resolves homepage product images and post front matter (`cover`, `coverImage` or `image`) against the selected commit under `site/`, `public/`, `static/` or the project root. Local linked SVG icons use Chromium when available. External image URLs are ignored.
- Store product images under `shots/`, `screenshots/` or `playwright/` and include the product name, such as `shots/atlas-desktop.png`. Suffixes like `-gameplay` and `-screenshot` work elsewhere too. If a project has no catalog, ReelHive can use a conventionally named app icon or logo and up to four images from committed shots or screenshots folders.
- Optionally choose **Extra screenshot folder** or `--media-dir ~/screenshots` for named PNG, WebP or JPEG captures alongside a local site. The folder is read directly, one level deep.
- Use stills up to 8 MB, at least 32 pixels per side and up to 20 megapixels. The review holds up to nine stills per gallery and 26 highlights. Missing media falls back to type. [Privacy and local caching](privacy.md#year-in-review) explains what stays on disk.

## How to read the numbers

The selected calendar year runs from January 1 through December 31 or today in UTC. **Include tags, releases and pipeline activity** starts enabled. Turn it off or use `--no-activity` to skip these statistics.

- Local Git counts annotated tags by tagger date and lightweight tags by target commit date. Public GitHub URLs count tags pointing to commits in the selected year’s default-branch history. Repeated tag name and object pairs count once.
- For local checkouts, enable **Read releases and Actions** or `--github-stats` to use your signed-in GitHub CLI for GitHub origins. Public GitHub URLs use the anonymous API. Published releases exclude drafts and prereleases and use publication time. Workflow counts use run creation time and show successful runs separately. The totals cover records still available from GitHub.
- Without run data, ReelHive can show commits changing CI configuration for GitHub Actions, GitLab CI, Jenkins, CircleCI, Azure Pipelines, Bitbucket Pipelines and Travis CI. Such commits never count as executions.
- Missing permissions, request limits or an incomplete tag or release listing are flagged in **Source checks**. Only complete results contribute to totals. ReelHive reads up to ten pages of 100 tags or releases per project and omits the metric when the last page is still full. Zero totals do not receive a celebration card.
- Local Git uses commits reachable from HEAD, including merges, by UTC committer date. Use full checkouts. Public GitHub URLs use the default branch and the unauthenticated commits API. Rate limits or more than 2,000 commits per repository across the analysis period require a local checkout.
- Each commit hash and each active calendar day count once across all repositories. A positive comparison uses the previous year through the same month and day. Without a positive comparison, ReelHive can show the date a commit threshold was reached. A tied peak uses the earliest month.
- Local site discovery uses the last first-parent snapshot by the end of the selected year or today. Homepage names are catalog entries, not claims about launch dates. ReelHive looks for h3 headings in sections with IDs apps, products, games, tools or open-source in site/index.html or index.html. It shows up to three cards of names per category.
- Dated HTML, Markdown and MDX files in content/blog, content/journal, content/weekly, content/posts, _posts and blog contribute to the publication counts. Use simple front matter between lines of three hyphens, with a title or headline, ISO date or published date, and optional publication of blog, journal or weekly. Templates, drafts marked draft: true, unpublished entries, future dates and symlinks are skipped. Entries with the same category, date and title count once. Scans are capped at 2,000 files and 16 MB per project.
- A portfolio leads the story when detected. Otherwise ReelHive suggests up to three short milestones from feature, launch and similar commit subjects. The suggestions and numbers are editable. A recap includes a thank-you and a toast to the following year.

The run saves the reviewed cards and the render spec. It does not save raw Git logs, input paths or contributor lists. The project name defaults to the repository name for one source. Review all visible text before sharing.
