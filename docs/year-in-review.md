# Year in Review

## Feature plan for v0.15.0

1. **Collect.** Give Studio or the CLI a year and one or more local Git projects, public GitHub URLs, personal highlights, or a mix. Default to the current year, portrait video and no Mr.D credit.
2. **Analyze.** Count unique commits and active days, chart the months and compare matching periods. Suggest dated milestones from commit subjects. Never infer customers, revenue, impact or personal productivity from Git activity.
3. **Review.** Show the proposed sequence in Studio before rendering. Let the creator correct or remove suggestions and include achievements outside Git. Keep a reproducible snapshot without repository paths or author identities.
4. **Celebrate.** Open on the year and project, reveal the numbers, celebrate specific wins, thank the people involved and toast the next year. Use kinetic type, animated charts and a licensed uplifting track. Keep the entire creative process local.
5. **Deliver.** Queue the reviewed snapshot → build scenes → render → check measured layouts → master MP4. Stop on failed checks. Keep checkpoints and downloads in Runs.

Release checks cover year boundaries, shared history, empty inputs, notes alone, opt-in credit, Studio and CLI flows, and a real mr-d.dev export.

## Make a recap

In Studio, open **Year in Review**. Add full paths to local Git checkouts or public GitHub repository URLs, one per line. A project name is optional. For a non-code story, enter just your personal highlights. You can also mix both sources.

Choose **Review highlights**. Check commit subjects and publication titles for private information. Edit or remove individual moments, add your own, then select portrait, square or landscape. Turn on the Mr.D credit if you want it. **Create year in review** sends the approved list to Runs. To make another cut, open that run and choose **Edit highlights and make a new video**. No repository access is needed for this step.

The CLI supports the same sources. Preview prints the proposed story. Remove `--preview` to render.

```bash
uv run reelhive recap --project "Studio" --year 2026 \
  --repo ~/projects/website --repo ~/projects/app \
  --highlight "Held our first community workshop" --preview

uv run reelhive recap --project "Design team" --format 16:9 --mr-d \
  --highlight "Welcomed three new designers" --highlight "Published our design system"
```

By default the year is the current UTC year and the format is 9:16. Add up to ten repositories and eight highlights of up to 80 characters each. Use `--no-milestones` to skip automatic Git milestones and `--no-portfolio` to skip homepage and publication discovery. The local renderer uses the bundled CC0 track *The World Is Ours* by Zane Little Music. It needs no voice download or AI provider.

## How to read the numbers

- Local Git uses commits reachable from HEAD, including merges, by UTC committer date. Use full checkouts. Public GitHub URLs use the default branch and the unauthenticated commits API. Rate limits or more than 2,000 commits per repository across the analysis period require a local checkout. Public URLs provide history only.
- Each commit hash and each active calendar day count once across all repositories. A positive comparison uses the previous year through the same month and day. Without a positive comparison, ReelHive can show the date a commit threshold was reached. A tied peak uses the earliest month.
- Local site discovery uses the last first-parent snapshot by the end of the selected year or today. Homepage names are catalog entries, not claims about launch dates. ReelHive looks for h3 headings in sections with IDs apps, products, games, tools or open-source in site/index.html or index.html. It shows up to three cards of names per category.
- Dated HTML, Markdown and MDX files in content/blog, content/journal, content/weekly, content/posts, _posts and blog contribute to the publication counts. Use simple front matter between lines of three hyphens, with a title or headline, ISO date or published date, and optional publication of blog, journal or weekly. Templates, drafts marked draft: true, unpublished entries, future dates and symlinks are skipped. Entries with the same category, date and title count once. Scans are capped at 2,000 files and 16 MB per project.
- A portfolio leads the story when detected. Otherwise ReelHive suggests up to three short milestones from feature, launch and similar commit subjects. The suggestions and numbers are editable. A recap includes a thank-you and a toast to the following year.

The run saves the reviewed cards and the render spec. It does not save raw Git logs, input paths or contributor lists. The project name defaults to the repository name for one source. Review all visible text before sharing.
