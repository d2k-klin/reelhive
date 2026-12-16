# Changelog

All notable changes to ReelHive are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.21.0] - 2026-12-16

### Added
- [Local evaluations](https://github.com/d2k-klin/reelhive/blob/v0.21.0/evals/README.md) can use GitHub Copilot to generate drafts and score them without an Anthropic API key. Run `make eval-smoke` for five briefs or `make eval-gate` to compare all 24 with the saved baseline. Both commands use Copilot quota.

### Changed
- GitHub Actions uses fake providers. CI runs one job per PR revision with a ten-minute limit and cancels superseded runs. Python 3.11 and checks on direct pushes are available by manual dispatch.
- The music agent now gets specific guidance for Cheerful, Professional and Happy tracks.

Use the [source installation guide](https://github.com/d2k-klin/reelhive/blob/v0.21.0/docs/getting-started.md) to include the evaluation harness, music library and renderer.

## [0.20.0] - 2026-12-16

### Added
- Five new [bundled tracks](https://github.com/d2k-klin/reelhive/blob/v0.20.0/assets/music/README.md) include Happy Moments, Bright Eyes, Catchy Swing, City Sunshine and Exploration Theme.
- Choose Happy, Cheerful or Professional in Studio and saved defaults. Preview tracks by mood or pick an exact recording at any customization level.

### Changed
- [Year in Review](https://github.com/d2k-klin/reelhive/blob/v0.20.0/docs/year-in-review.md) features Happy Moments, Bright Eyes and Catchy Swing alongside the default Feel Good. Try `--music happy-moments.mp3` or `--music none`. Saved recap briefs reflect the selected track’s mood.

Install from the [source checkout](https://github.com/d2k-klin/reelhive/blob/v0.20.0/docs/getting-started.md) to include the music library and renderer.

## [0.19.0] - 2026-12-16

### Changed
- [Year in Review](https://github.com/d2k-klin/reelhive/blob/v0.19.0/docs/year-in-review.md) now uses the AI creative director automatically when a script model is configured. Clear **Use AI creative director**, pass `--no-director`, or send `creative_director: false` for local planning. If the model is missing or fails, ReelHive uses the local template automatically.

### Added
- The illustrated Year Wrapped guide covers personal highlights, creative focus, editing, privacy and the controls for Studio, CLI and API users.

## [0.18.0] - 2026-12-16

### Added
- **Year in Review** can use your selected script model as a creative director. Give it an optional focus and review the proposed order, cover images, short narration, thank-you and toast. The local template remains the default.
- Source cards, charts and statistics come from the analyzer. The director references existing cards and images by number. An unavailable model or invalid draft falls back to the local template with a visible notice.
- Enable direction in Studio or use `reelhive recap --director --narrate`. See the [guide](https://github.com/d2k-klin/reelhive/blob/v0.18.0/docs/year-in-review.md#optional-ai-creative-director) for privacy, customization and CLI examples.

### Changed
- Updated the GitHub Copilot SDK, Studio and renderer dependencies. Supported Node.js versions are 22.x from 22.22.2, 24.x from 24.15.0, and 26 or newer. The doctor command checks these versions.
- Storyboard scene buttons expose their visible text to assistive technology. The release job verifies the tag commit is on main before publishing.

## [0.17.0] - 2026-12-16

### Added
- **Year in Review** checks for existing screenshots first, then uses Playwright to capture missing previews from public apps, tools and games. Direct demo links, public GitHub images and offline sample reports are supported.
- Review Git tags, published GitHub releases, workflow runs and successful runs for the selected year. Local repositories can also show changes to CI configuration. Hosted statistics for local checkouts are opt-in through the GitHub CLI.
- **Source checks** identifies captured previews, cached images and unavailable data before rendering. Successful previews are cached for 24 hours.
- The CLI adds `--capture`, `--site-url`, `--product-url`, `--github-stats` and `--no-activity`. See the [Year in Review guide](https://github.com/d2k-klin/reelhive/blob/v0.17.0/docs/year-in-review.md).

### Privacy
- Studio enables missing screenshot capture by default for repository reviews. Disable capture and hosted activity for a local-only review of local projects. Live previews show the current website, including when you select a past year.

## [0.16.0] - 2026-12-16

### Added
- New Year in Review projects open in **Showcase**, a landscape template with app icons, screenshot galleries, publication covers and animated charts. Classic posters, portrait and square formats remain available.
- Discover images in committed local projects, match an optional screenshot folder and review, remove or upload stills in Studio. Reorder moments and customize the thank-you and toast.
- Preview a soundtrack or choose no music. New reviews start with *Feel Good*, a relaxed beat. Two new CC0 piano options are *Lifewave 2k* and *First Light Particles*. Music-only recaps now target a quieter −23 LUFS.
- Edit short motivational notes and choose a local narrator. Blank notes leave space for the music. Turn off both tracks for a silent cut. Spoken notes include timed subtitles.
- The CLI supports `--media-dir`, `--template`, `--music`, `--narrate` and `--voice`. See [Year in Review](https://github.com/d2k-klin/reelhive/blob/v0.16.0/docs/year-in-review.md).

## [0.15.0] - 2026-12-16

### Added
- Create a **Year in Review** video in Studio or with `reelhive recap`. Combine local Git projects, public GitHub histories and personal highlights, or start with highlights alone.
- Discover apps, games, tools and dated publications in supported local sites. Review milestones, monthly charts and year-over-year activity before rendering.
- Export a music-led recap in portrait, landscape or square with an optional Mr.D end credit. No AI key is required.

## [0.14.0] - 2026-12-12

### Added
- Edit scenes in a visual storyboard with drag-and-drop ordering, keyboard-accessible move buttons, text insertion, duplication, deletion and draft undo/redo.
- Zoom and scrub a proportional timeline and preview the full silent sequence. Scene saves keep approved media attached to its source and recalculate narration, captions and timing.

## [0.13.0] - 2026-12-12

### Added
- Choose Minimal, Cinematic, SaaS Launch or Documentary in Style & brand. Each preset directs camera movement, transitions, typography and accents while preserving brand colors. Classic remains the default.

## [0.12.0] - 2026-12-12

### Added
- The opt-in AI frame review compares neighboring shots and can correct individual layouts, backgrounds, supporting type and pointer distractions before rendering again.
- Visual review history shows scores and the reason for each targeted correction. Targeted edits preserve narration and approved imagery.

## [0.11.0] - 2026-12-12

### Added
- Demonstrate a workflow on still images with an animated pointer, click pulse and scrolling. Place targets on a capture in the studio or use measured page controls. Clicks never reach the live site.

## [0.10.0] - 2026-12-12

### Added
- Match website colors, heading weight, type style and button shape during website discovery. Choose whether to use the site's styling in the studio.
- Bundled Source Serif 4 and Roboto Mono join Inter for local, consistent playback and export.

## [0.9.0] - 2026-12-12

### Added
- Cinematic continuity carries the previous image behind an explanation with soft focus and a gentle zoom.
- Screenshot close-ups spotlight the selected region. Choose an automatic, clean or overlaid slide in the scene editor.

## [0.8.0] - 2026-12-12

### Added
- **Match visuals** picks one palette for the whole video from the logo, selected images, screenshots and
  clip posters. Sampling runs locally. Brand colors take priority and **Dark** keeps a dark background.

### Changed
- Titles, descriptive slides, product shots, photo captions and closing screens share the same colors and
  accent marks. Text shades adapt for readability on light and dark backgrounds.
- Short facts without numbers use the headline style. Problem slides only show a subline when one is provided.

### Fixed
- Incoming text could flash over the previous headline before its entrance animation.
- The studio now saves the displayed Brand swatches as soon as you select Brand. Switching to Match visuals
  clears the color overrides.

## [0.7.2] - 2026-11-21

### Fixed
- Rendering on Ubuntu 23.10+ (and other distros that restrict unprivileged user namespaces) failed with Chrome's
  *No usable sandbox*. The render error now names the `sysctl` that fixes it; ReelHive never turns the sandbox off.
- Connecting a publishing platform that isn't configured showed nothing in the studio; the Publish panel now shows
  the server's reason.
- Result actions, the cut selector and the publish platform columns line up in the studio.

### Changed
- Node 22.12+ is required (vite 8 and vitest 5); `reelhive doctor` checks it.
- Dependencies: vite 8, vitest 5, CopilotKit 1.83.0, `@ag-ui/client` 1.0.2, `ag-ui-protocol` 1.0.0,
  `github-copilot-sdk` 1.0.28, lucide-react 1, and minor and patch bumps.
- The nightly workflow runs only on manual dispatch.
- README quick start, requirements and project metadata for a public audience.

## [0.7.1] - 2026-11-04

### Fixed
- Clearing **Made for** in the studio now drops the `punchy` pacing it set, back to `balanced`. Before, a landscape
  video kept the 2.5-second social cut (and its short, rushed lines), unseen at Low customization.

### Changed
- **Pacing** help gives each option's seconds per screen; **Narrator** explains when to leave it empty and gives
  working examples with a voice to pair each with.

## [0.7.0] - 2026-11-04

### Added
- `repo`: a public GitHub repository URL or a local project folder as a source. Research reads its file tree,
  READMEs, docs and build manifests (never source code, hidden files such as `.env`, or anything behind a symlink),
  and up to 12 of its own images (diagrams, screenshots) become scene images in `visuals/repo/`, carried into cuts.
  A GitHub repository is shallow-cloned and deleted once read; nothing in it runs. **Code repository** in the studio.
- `kind: architecture | user | developer` (**Kind of video** in the studio): the video's angle, read by every agent
  with the brief. Research also returns the system's `components` when a repository or document shows them.
- `examples/briefs/architecture.yaml`.

## [0.6.1] - 2026-10-18

### Changed
- A repaired plan gets the story review too. Before, the critic's rubric ran only when a plan passed its hard checks
  the first time, so a long video that needed a timing repair (most do) was never story-reviewed, and a plan the
  rubric sent back was never judged again. `recheck` now runs the rubric once its gates pass, unless the story is
  already approved. The rubric may ask for at most two story repairs; after that the video goes ahead with the
  reviewer's notes in the run log rather than stopping. Costs one more model call on a repaired plan.

## [0.6.0] - 2026-10-17

### Added
- `platform: reels | shorts | tiktok` (**Made for** in the studio): a vertical, punchy, captioned cut. It opens on a
  settled hook, so the first frame (the feed's autoplay and cover) is readable; the intro screen shortens to 1.5 s;
  and on 9:16 every shot is laid out clear of the app's buttons and captions, which the layout review checks.
- `pacing: punchy`: about one cut every 2.5 s (4 s at most), with quicker entrances (0.5 s) and transitions (0.4 s).
- The mix is mastered to -14 LUFS integrated and -1 dBTP (two-pass `loudnorm`, linear gain), the level YouTube,
  Instagram and TikTok play at, so a video is no longer turned down or left quieter than its neighbours.
- `examples/briefs/reels.yaml`.
- Product data: research reads the products a website describes in its schema.org structured data (Shopify,
  WooCommerce and most store themes): name, price, rating and reviews, and saves up to six product photos, fetched
  only from public addresses and re-encoded, which join the catalog as `Product photo: <name>`.
- Two templates: `offer` (the price, with an earlier price struck through as it lands) and `review` (a customer's
  quote under drawn stars). A new hard check, `claims`, fails any price, quote or rating that isn't in the brief or
  the product data; the fixer copies the source's words or changes the template.
- New cuts: `reelhive cut <run> --for reels|shorts|tiktok [--duration N] [--format F]`, or **Make a cut for** on a
  finished video in the studio, makes a new run from the same story and material. It reuses the research and the
  product photos (the website isn't read again) and hands the writer the original script to condense.
- Photo stories: the `photo` template shows one of the user's photos across the whole frame under a slow camera
  move (push in, pull out, pan) with an optional caption, and photos dissolve into one another. The writer sees the
  photos in the order they were taken (EXIF), with their captions or opt-in vision descriptions, which are now made
  once per run. A new hard check, `repeats`, keeps each photo to one scene.
- `narrator`: the character the whole narration speaks as. A funny narrator jokes about what the sources really
  show, never at the expense of the people in the photos; the critic judges it.
- `voice.name`: ten Kokoro voices with a character of their own (`reelhive voices`, or **Narrator** in the studio).
- `reelhive run` takes several briefs: all are checked first, then made in turn, with a summary at the end.
- Writer, planner and critic prompts know about videos made for a feed: a hook that works in two seconds, the
  product shown early, proof and the offer before the call to action.

### Fixed
- Photos from a phone showed sideways: phones store a portrait sideways with a rotation tag, which uploads and copied
  images now apply (keeping the photo's EXIF date).
- The studio's quality checks showed "Production check" for the shot length check (and would have for the new
  `claims` and `repeats`); every check has its own label now, and a contract test keeps the labels in step with the
  checks the critic and the review emit.
- Six studio end-to-end tests had gone stale with the 0.5.2 studio redesign (capture settings start folded away;
  key-point actions are laid out on the row's grid), so CI's `ui-e2e` job failed. The tests follow the studio again.

### Changed
- Scene images need 720 px on every side in every format (was the format's full frame, such as 720×1280 for
  9:16), so square product photos can be used in a vertical video; the sharpness check still measures how large
  each is drawn.

## [0.5.2] - 2026-10-14

### Changed
- Shots hold a little longer: about 5.5 s on average at `balanced` (6.5 s slow, 4.5 s fast), the longest 8 s (9 s,
  6.5 s). A 99-second video has about 17 shots instead of 21; a beat may carry up to 15 words.
- The word target uses Kokoro's measured rate on real product scripts (145 wpm, was 161 measured on plain text), so
  long drafts land on the target instead of overrunning by about 15% and losing narration to the repair.
- The script writer's output model holds the script to at most 10% over its word target (under is fine), so an
  overlong draft is shortened by the writer itself, within its call.
- The intro screen opens the video again. The cold open (the hook first, the intro after it) is now the brief's
  `cold_open: true`, or **Hook before intro** in the studio.

## [0.5.1] - 2026-10-13

### Fixed
- Long videos with many short beats overran their target (a 99-second brief drafted at 117 s) and could stop after
  the repair. Kokoro pads every clip with about 0.8 s of silence, which the timing model counted as speech and then
  padded again; with 21 beats that was 17 s. Clips are now trimmed to their speech (`trim_silence()`, word times
  shifted to match), so the voice flows and the draft lands on the target.
- The scene planner and the fixer are held to a reading budget per scene: on-screen words a viewer can read while
  that scene's narration plays (4 words a second, more with a `hold`). It is a validator of their per-run output
  model, so a five-item list on a short beat is fixed before anything is voiced, instead of failing the
  `reading_time` check after the repair and stopping the run. The planner sees each beat's budget in its prompt.
- Dense beats (names, numbers, acronyms) ran past the longest shot: the voice reads them at about 125 wpm, not
  161. The script writer's and fixer's output models now cap words per beat at what one shot holds at that rate
  (12 balanced).
- A plan that still failed its checks after one repair stopped the run, even on a near miss. `recheck` now sends it
  back to `fix` while repairs are left (`MAX_PLAN_REPAIRS`, 3): a bounded cycle like the cut-review loop.

## [0.5.0] - 2026-10-12

### Added
- **Publishing** to YouTube, LinkedIn, TikTok and Instagram Reels, from your machine with your own developer apps
  and accounts (`reelhive connect`, `accounts`, `disconnect`, `publish`, and a Publish panel in the studio). Two
  Strands graphs with a human approval between them: `ready -> publish` drafts the copy per platform (held to each
  platform's limits by a per-run output model), and `ready -> post_<platform>` posts to every chosen platform in
  parallel. `ready` gates credentials, sign-ins and each platform's video rules before any model call or upload; a
  platform that fails doesn't stop the others, one already live is never posted twice, and an interrupted upload is
  never retried silently. Sign-in is OAuth with a loopback redirect, state and PKCE; tokens stay in
  `~/.reelhive/accounts`, owner-only. The subtitles go up as captions on YouTube and LinkedIn, and posts are
  labelled AI-generated where the platform supports it (`publishing.label_ai`). See docs/publishing.md.
- **Sound design.** A `sound` agent between `review` and `master` may add a few quiet effects (whoosh, swish, click,
  pop, chime, low impact; a CC0 library synthesized by `scripts/make_sfx.py`), only on moments the renderer reported
  from its own clock (cuts, entrances landing, the camera closing in) and only with an effect that suits the moment.
  The budget (one per started half minute, at most 3), spacing (5 s) and levels under the voice are validators the
  model must satisfy; none is a valid answer, and often the right one. `sound_effects: false` turns it off.
- **Your own video clips** as scene visuals: MP4, MOV, M4V or WebM in the media folder or uploaded in the studio
  (up to 200 MB). The planner picks a clip by its exact name from its caption, length and size; the resolver
  normalizes it once (H.264, 30 fps, muted, never enlarged, phone rotation applied) and the renderer plays it in the
  device frame, holding the last frame if the scene runs longer.
- **Subtitle files.** Every narrated video gets `video.srt`, `video.vtt` and a selectable subtitle track in the MP4,
  with the same phrases as the burned-in captions (contract-tested against the renderer). Downloads in the studio.
- The layout report now carries each shot's moments (`Moment`: cut, arrive, focus) as well as its geometry.
- **Shorter shots.** The picture now changes about every 4.5 s (balanced; 5.5 s slow, 4 s fast) instead of once per
  key point (about 9-10 s in a 60-second video). The script has one short beat per shot (`beats_for()`: the time for
  scenes over the pacing's average shot), enforced by the script writer's per-run output model, and a new
  `shot_length` hard check fails any screen held longer than the pacing allows (7 s balanced) or a slow average; `fix`
  splits those scenes at sentence boundaries.
- `documents`: PDFs and slide decks as sources. Research reads their text; their pages become scene images the
  planner can pick by name. Upload them in the studio (up to 50 MB each).
- `context`: free-text extra info (facts, pricing, release notes) for every agent and for research.

- Directed video. The scene planner now directs each shot: a `layout` (product centred, or beside its text), a
  `hold` (stillness after the voice so a frame can be read) and a close-up `region` of a screenshot page. Regions are
  measured from the page's DOM at discovery and again at capture, so no pixels go to the planner and the box always
  fits the screenshot.
- `review` node: the rendered cut is checked like a motion designer previews it. Layout gates run on the geometry
  the renderer measured (text inside the safe area, nothing overlapping, type readable on a phone, no blurry
  close-ups); with `frame_review: true`, a vision model also scores one settled frame per shot. A failure loops back
  through `fix -> recheck -> render` (a bounded cycle in the production graph, at most 2 repair rounds).
- `reading_time` hard check: at most four on-screen words per settled second.
- Word-by-word captions (`captions: true`, a toggle in the studio): the narration in short phrases below the content,
  each word lighting up as it is spoken. Timed from Kokoro's own word timestamps, so they also work with the
  narrator off. The caption band is reserved in the layout and checked by the review gates.
- An **AI quick actions** switch on the Script and Scenes screens (the same per-device setting as in Settings).
- A new renderer motion system: elements arrive in reading order on an exact-length spring, one transition grammar
  (the device carried between product shots, a settle into the intro and closing, a push otherwise), device frames
  with depth, a camera that closes in on regions, a drifting backdrop, a counting stat, and the bundled Inter font.

### Changed
- `master` mixes narration, ducked music and sound effects, and writes the subtitles.
- The pause after each beat follows pacing (`TAILS`: 0.6 / 0.5 / 0.35 s, was 0.7 s for all), the word target
  budgets each scene's normal pause, and pace no longer counts the pause between beats as silence.
- Scripts and high-level briefs take up to 40 beats or scenes (was 12).
- `probe()` reports a clip's display size with its rotation applied.
- Studio uploads accept clips; the upload request limit is 201 MB on `/api/uploads` only.
- `httpx` is a direct dependency (the platform APIs).
- The TTS interface returns a `Speech` (length and timed words) instead of seconds.
- `render` is split into `render` (silent cut and layout report), `review` and `master` (audio mix and mux).
- The intro follows an opening hook (a cold open) instead of always playing first (`SceneSpec.intro_at`).
- The closing frame settles for a second and stays on screen under the end credit instead of fading out.
- `pacing` now sets narration density: `slow` 100-135, `balanced` 130-170, `fast` 145-175 words per minute; planned
  holds don't count against the pace.
- The studio's visual source now defaults to `auto`, so the website's screenshots, uploaded images, documents and
  generated images combine out of the box.

### Fixed
- With Copilot, "Let AI describe my images" no longer fails the scenes step: descriptions are skipped and the run
  matches on filenames and captions.
- A blank image folder means no images (it used to resolve to the working directory).
- Research also reads a public App URL when no product website is given (local dev apps are never sent).

## [0.4.0] - 2026-10-09

Notes in, story out: the brief is raw material and the agents do the storytelling.

### Added
- **Research step** (`research`, between brief and script): reads the product website (optional `website` field; same origin, up to 10 pages, masked selectors removed) and writes `research.json` product notes (what it is, correct names, offerings, pains, facts, what each note refers to). The writer, scene planner, critic and fixer build on it. Skipped without a website or when the site can't be read.
- `website` in the brief: researched, and used as the screenshot source unless `visuals` says otherwise.
- Studio: Product website field, **Clear form** button (back to your saved defaults), notes-first labels and help.

### Changed
- **Key points are notes, not copy.** The agents may merge, split and reorder them and write their own wording; beats and scenes record the notes they tell (`covers`), and the gate checks only that every note is told.
- **The closing is an idea.** It is always polished into a finished call to action (typos and names fixed) and no longer checked verbatim; the critic judges it, together with misspelled names, invented facts and broken text. The closing may be up to 200 characters. The eval metric "closing exact match" was removed.
- Prompts for the writer, planner, fixer, critic and suggester were rewritten for storytelling from rough notes.
- **Customization level** (was "control level") is now **Low / Medium / High**: low means the agents own more of the work. `small` is still accepted as `low`. Example briefs are now `low.yaml` and `low-screenshots.yaml`.
- "Run bundle" is now **Download all files (.zip)**, with help explaining what is inside.
- The Frame preview no longer shows your first note as a headline.

### Fixed
- Low-level runs could fail right after the script with `list.remove(x): x not in list` (a race between the draft job and the production job it queues).
- Approving a stopped run replayed the old stop instead of re-checking; approving again now re-runs the quality gates.
- A slow voice could make the duration and pace gates impossible to satisfy together: the pace floor now follows the voice's measured rate, and the fixer gets a word budget at that rate.

## [0.3.0] - 2026-10-09

The studio teaches its own workflow, plus fixes found by the first real productions.

### Added
- **Guided studio:** Mr.D's guide on every page and run state says what is happening, what comes next and when you need to act, based on the real run state.
- **Field and action help:** a keyboard-, mouse- and touch-accessible help button beside unfamiliar settings and actions, explaining consequences, saving, cost, privacy and approvals. It follows its button when the page scrolls.
- **Readable production progress:** the run screen shows stages and quality results in plain language instead of raw events and infrastructure names; diagnostic logs stay downloadable.
- **Illustrated UI guide:** [`docs/ui-guide.md`](docs/ui-guide.md) walks through the studio screen by screen with screenshots; [`docs/ui-tutorial-plan.md`](docs/ui-tutorial-plan.md) records the approach.
- UI tests for the guided flows (field help, brief import and export, sign-in completion, saving scene edits before approval, script approval, run library keyboard access, image approval, settings), with axe at 390 px and 1440 px in both themes.
- The `graphify` project skill for coding agents.

### Changed
- Studio: the brief file actions now share one name, **Import brief file** (top of the page) and **Export brief file**. Export moved to the bottom of the last step, next to the final button, so you export a completed brief.

### Fixed
- Field help tooltips closed as soon as opening them scrolled the page (keyboard focus, taps near the edge, small screens); they now follow their button. This made the tutorial UI tests fail on Linux CI.
- Downloading a live run's `run.log.jsonl` (or another JSON state file) could abort when the run appended to it mid-download; the server now sends a consistent snapshot.
- The image-approval UI test fixture used an invalid brief (`visuals.source: images` without its folder).
- Rendering failed at the very end with `spawn .../ffprobe EACCES` when `node_modules` was installed without install scripts (`npm ci --ignore-scripts` skips the `chmod u+x` of Revideo's bundled ffprobe). The render bridge now restores the execute bit itself, `reelhive doctor` checks it, and the error explains the fix.
- Render progress is logged per percent instead of per frame (a 90 s video wrote about 2,700 events per render attempt into `run.log.jsonl`).

## [0.2.0] - 2026-10-09

M6: AI quick actions with CopilotKit.

### Added
- **Quick actions in the studio:** the selected beat (Script screen) or scene (Scenes screen) gets 3-4 suggested edits as buttons, rendered by CopilotKit from an AG-UI `propose_suggestions` tool call. One click regenerates only that beat or scene; **Undo** restores the previous version; **More ideas** asks for a fresh set; an on/off switch is in Settings.
- `POST /api/agui/suggest` (`server/agui.py`): an AG-UI endpoint over the validated, version-cached `suggest` agent, behind the same token, Host and Origin checks. No CopilotKit runtime process is needed.
- Undo: previous versions are kept in `runs/<run>/versions/`; `POST /api/runs/{id}/script/undo`, `POST /api/runs/{id}/scenes/{n}/undo`, and `reelhive undo <run> --scene N | --script`.
- `reelhive suggest <run> --beat N --apply K` and `--more`; `suggestion.applied` and `version.restored` events.
- An eval metric for quick actions (specific, label fidelity, variety, safe) with `evals/rubrics/suggestions.md`.
- Browser tests for quick actions against the real server with a fake model, including that no request leaves 127.0.0.1; a unit test that malformed tool output is rejected.

### Fixed
- The Scenes screen went blank whenever the live preview changed: React 19 sets custom-element props as properties, and Revideo's `<revideo-player>` has a getter-only `variables`. A small shim adds the setter, and an error boundary now shows a message instead of a blank page.
- Colour contrast of the "Live" indicator (WCAG AA).

### Security
- CopilotKit's `@scarf/scarf` install analytics are disabled (`scarfSettings` in `package.json`).

## [0.1.0] - 2026-10-09

The first public release: milestones M1 to M5, plus the backend of M6.

### Added
- **M1, `small` level end to end:** `reelhive run brief.yaml` turns a brief into a narrated 16:9 MP4 with ducked background music. Two Strands graphs (draft and production) with parallel branches, a conditional `fix` path and custom deterministic nodes; Kokoro TTS; a Revideo renderer driven by a validated scene spec; the "Made with ReelHive by Mr.D" credit (end card or corner badge, `REELHIVE_DISABLE_CREDIT=true` to hide it; the metadata tag is always written); `reelhive doctor`.
- **M2, `medium` level:** script approval stop (`reelhive approve`), 9:16 and 1:1, brand colors and logo, voice accents and speed, tone, pacing, music mood and CTA URL. Providers: Claude, Bedrock, OpenAI, Ollama and GitHub Copilot (through the Copilot SDK, locked down to a single submit tool), with per-node overrides. Visual sources: provided images, masked screenshots with saved login state (`reelhive login`, `reelhive capture`), OpenAI concept generation with a cache and a cap, and `auto` fallbacks; generated images never stand in for product UI. Templates `image-full` and `screenshot-pan`.
- **M3, `high` level and the local studio:** write every scene yourself (template, text, narration, duration, voice, image), with stops after the script and after the scenes, image approval, `reelhive approve-scenes`, `reelhive regen --scene N`, cancel and `reelhive resume` from checkpoints. Templates `problem`, `stat` and `bullets` (eight in all). `reelhive ui`: a React studio served by a FastAPI app bound to 127.0.0.1 with a launch token and Host and Origin checks, covering brief setup, uploads, screenshot tests and login, YAML import and export, script and scene editing with a live Revideo preview, the live graph and gate log, run history, downloads and settings. The UI's API types and brief validator are generated from the Python models.
- **M4, evals:** `reelhive eval` compares providers on a 24-brief dataset in spec-only mode (no video, no paid images), with deterministic metrics, an LLM judge with fixed rubrics, Markdown/HTML/JSON reports and a 5% regression gate (`eval-gate.yml`). Nightly slow tests and a Claude smoke eval.
- **M5, docs and release:** a README in every folder (what it is, what's in it, how to extend it), architecture and learning notes, the brief and template references, community files, issue and PR templates, Dependabot, CODEOWNERS, and a release workflow. The demo video is made with ReelHive.
- `reelhive init`, `reelhive voices` and `reelhive preview --scene N`; `examples/briefs/high.yaml`; the run log now records when the visible credit is disabled.
- `design/`: the Mr.D style guide and prompts for the remaining mascot poses, role portraits and icons, and `scripts/generate_assets.py` to make candidates from the reference artwork.
- **M6 (backend), quick actions:** a `suggest` agent that offers 3-4 specific edits for one beat or scene, cached per version and logged as `suggestion.offered`; `reelhive suggest <run> --beat N | --scene N`. The CopilotKit buttons and one-click apply follow in 0.2.0.

### Removed
- The raw source PNGs of the Mr.D artwork from `assets/brand/` (about 8 MB). Only the WebP files the UI uses ship; originals belong in the brand archive (they remain in Git history).

### Fixed
- Short videos (15-20 s) overran the duration check because the script's word target ignored per-scene padding; found by the first eval dry run.
