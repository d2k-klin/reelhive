# Year in Review

New reviews start with **Showcase** in landscape (16:9). It pairs warm white and lime type with real project imagery. On square and portrait videos, galleries move below the title. Choose **Classic** for colorful text posters. Mr.D credits are optional in both templates.

## Make a recap

In Studio, open **Year in Review**. Add full paths to local Git checkouts or public GitHub repository URLs, one per line. A project name is optional. For a non-code story, enter just your personal highlights. You can also mix both sources.

Choose **Review highlights**. Use the up and down arrows to order the story. Remove any thumbnail with its × button and use **Add image** to attach PNG, JPEG or WebP stills to a moment. Place extra images on their own highlight if a monthly chart occupies the frame. The opening collage samples the remaining images automatically.

Preview a **Background music** track or select **No music**. The default is *Feel Good*, a relaxed beat that leaves room for narration. For a calm ambient track, choose *Another August*. Try *Lifewave 2k* for a lift, or *First Light Particles* for a softer piano bed. The [library](../assets/music/README.md) lists artists and sources.

Studio starts with **Motivational narrator** enabled. Change the voice, rewrite the opening, chapter and closing notes, or leave any note blank for a pause. Each spoken line can have up to 120 characters. Scenes expand to fit the recorded voice and the export includes selectable subtitles. First use may download Kokoro model and voice files. Disable narration and choose **No music** for a silent export.

Edit the thank-you and toast before creating the video. Check commit subjects and publication titles for private information. Edit or remove individual moments, add your own, then select portrait, square or landscape. Turn on the Mr.D credit if you want it. **Create year in review** sends the approved list to Runs. To make another cut, open that run and choose **Edit highlights and make a new video**. No repository access is needed for this step.

The CLI supports the same sources. Preview prints the proposed story. Remove `--preview` to render.

```bash
uv run reelhive recap --project "Studio" --year 2026 \
  --repo ~/projects/website --repo ~/projects/app \
  --highlight "Held our first community workshop" --music lifewave-2k.mp3 --narrate --preview

uv run reelhive recap --project "Design team" --format 16:9 --mr-d \
  --highlight "Welcomed three new designers" --highlight "Published our design system"
```

By default the year is the current UTC year and the format is 16:9. Add up to ten repositories and eight highlights of up to 80 characters each. Use `--no-milestones` to skip automatic Git milestones and `--no-portfolio` to skip homepage and publication discovery. Choose a bundled filename with `--music`, or use `--music none`. CLI narration is opt-in with `--narrate` and `--voice af_heart` (see `reelhive voices`). Use `--template classic` for text posters. Neither template requires an AI provider key.

## Where images come from

- Studio resolves homepage product images and post front matter (`cover`, `coverImage` or `image`) against the selected commit under `site/`, `public/`, `static/` or the project root. Local linked SVG icons use Chromium when available. External image URLs are ignored.
- Store product images under `shots/`, `screenshots/` or `playwright/` and include the product name, such as `shots/atlas-desktop.png`. Suffixes like `-gameplay` and `-screenshot` work elsewhere too. If a project has no catalog, ReelHive can use a conventionally named app icon or logo and up to four images from committed shots or screenshots folders.
- Optionally choose **Extra screenshot folder** or `--media-dir ~/screenshots` for named PNG, WebP or JPEG captures alongside a local site. The folder is read directly, one level deep. ReelHive uses existing screenshots and does not run your project. For a public GitHub URL, use a local checkout for automatic images or add your own stills in review.
- Use stills up to 8 MB, at least 32 pixels per side and up to 20 megapixels. The review holds up to nine stills per gallery and 26 highlights. Missing media falls back to type. [Privacy and local caching](privacy.md#year-in-review) explains what stays on disk.

## How to read the numbers

- Local Git uses commits reachable from HEAD, including merges, by UTC committer date. Use full checkouts. Public GitHub URLs use the default branch and the unauthenticated commits API. Rate limits or more than 2,000 commits per repository across the analysis period require a local checkout. Public URLs provide history only.
- Each commit hash and each active calendar day count once across all repositories. A positive comparison uses the previous year through the same month and day. Without a positive comparison, ReelHive can show the date a commit threshold was reached. A tied peak uses the earliest month.
- Local site discovery uses the last first-parent snapshot by the end of the selected year or today. Homepage names are catalog entries, not claims about launch dates. ReelHive looks for h3 headings in sections with IDs apps, products, games, tools or open-source in site/index.html or index.html. It shows up to three cards of names per category.
- Dated HTML, Markdown and MDX files in content/blog, content/journal, content/weekly, content/posts, _posts and blog contribute to the publication counts. Use simple front matter between lines of three hyphens, with a title or headline, ISO date or published date, and optional publication of blog, journal or weekly. Templates, drafts marked draft: true, unpublished entries, future dates and symlinks are skipped. Entries with the same category, date and title count once. Scans are capped at 2,000 files and 16 MB per project.
- A portfolio leads the story when detected. Otherwise ReelHive suggests up to three short milestones from feature, launch and similar commit subjects. The suggestions and numbers are editable. A recap includes a thank-you and a toast to the following year.

The run saves the reviewed cards and the render spec. It does not save raw Git logs, input paths or contributor lists. The project name defaults to the repository name for one source. Review all visible text before sharing.
