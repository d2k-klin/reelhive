# Brief reference

A brief is a YAML file of **notes**, not copy. Write the audience, story, key points and closing idea roughly; the agents research, interpret and write the actual wording (they fix typos and product names too). Unknown keys are rejected, so typos in field names fail early with a clear message. Examples are in [examples/briefs](../examples/briefs).

## Every level

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `level` | `low` \| `medium` \| `high` | `low` | Customization level: low = the agents decide most, high = you direct every scene. `small` is still accepted as `low` |
| `audience` | text | required | Who the video is for |
| `storyline` | text | required | The arc in a sentence or two |
| `features` | list, 1-8 | required | Key points as rough notes. The agents may merge, split or reorder them and write their own wording; the gate only checks that each note is told by some scene |
| `website` | URL | none | Product website: the `research` step reads up to 10 same-origin pages for facts and correct names, and it becomes the screenshot source unless `visuals` says otherwise. Its text goes to your agent provider. Shown small, without `https://` or `www.`, on the intro screen |
| `repo` | GitHub URL or folder | none | A public GitHub repository (`https://github.com/owner/name`, shallow-cloned, latest version only) or a local project folder. `research` reads the file tree, the READMEs, `docs/*.md`, architecture or design notes and build manifests (`package.json`, `pyproject.toml`, `go.mod`, `Dockerfile`, `docker-compose.yml` and similar), up to 20 files of 8000 characters. Source code, hidden files such as `.env`, vendored folders and symlinks are never read. Up to 12 of its own images (diagrams, screenshots, at least 720 px a side) are saved to `visuals/repo/`, captioned with the alt text the docs give them, and the scene planner can show them like your own images. The text goes to your agent provider; the images stay local. Nothing in the repository runs. A private or unreachable repository is skipped with a note |
| `kind` | `architecture` \| `user` \| `developer` | none | The video's angle, read by every agent. `architecture`: the system's real parts, how they connect and how data flows, preferring diagrams; `user`: one person getting something done, step by step, no internals; `developer`: what it is for, install or integrate, first steps, where next. Unset, a product explainer. Pairs well with `repo` |
| `documents` | list of paths, ≤5 | none | PDFs or slide decks (`.pptx`, `.ppt`, `.odp`). `research` reads up to 30 pages each, and the pages join the visual catalog so the scene planner can show a slide or chart by name. Decks need LibreOffice; otherwise export them as PDF. Page text goes to your agent provider; the pages themselves stay local. See [Visuals](visuals.md#documents) |
| `context` | text, ≤4000 | none | Extra info for the agents: facts, pricing, release notes. Every agent sees it, and `research` treats it as a source |
| `duration` | seconds, 15-180 | `60` | The 3-second intro and the end credit count toward it |
| `format` | `16:9` \| `9:16` \| `1:1` | `16:9` | 1920×1080, 1080×1920, 1080×1080 |
| `voice.gender` | `female` \| `male` | `female` | |
| `closing` | text, ≤200 | required | The idea of the closing call to action. The agents polish it into a finished line; it is never copied verbatim |
| `credit` | `end` \| `corner` | `end` | Hide with `REELHIVE_DISABLE_CREDIT=true` (env only) |
| `music` | true/false | `true` | Add background music. Off skips the music agent |
| `music_mood` | `calm` \| `upbeat` \| `dramatic` \| `inspiring` \| `tech` \| `cheerful` \| `professional` \| `happy` | chosen by the music agent | |
| `music_track` | file name | chosen by the music agent | An exact [library track](../assets/music/manifest.json) overrides the mood |
| `music_volume` | 0-1 | `0.3` | Music level under the voice, before ducking |
| `visuals` | block | none | See [visuals.md](visuals.md) |

At `low`, accent and speed are fixed to `us` and `1.0`, and production starts straight after the script.

Every video opens with a 3-second intro screen: the product name, a one-line tagline and, when you gave a `website` or `cta_url`, the address in small letters. The agents write the name and tagline; the name is spelled with exactly the capital and small letters of the website (or, without a website, of your notes). The same address is shown small under the closing call to action. To fix the words yourself, set `intro` (any level).

## Medium adds

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `voice.accent` | `us` \| `uk` | `us` | Kokoro voices: `af_heart`, `bf_emma`, `am_michael`, `bm_george` |
| `voice.speed` | 0.8-1.2 | `1.0` | Kokoro speaking speed |
| `voice.name` | `af_heart` \| `af_bella` \| `af_nicole` \| `am_michael` \| `am_fenrir` \| `am_puck` \| `bf_emma` \| `bf_isabella` \| `bm_george` \| `bm_fable` | none | A Kokoro voice with a character of its own, for a narrator who is part of the story (`reelhive voices` describes each). It sets the gender and accent, and is kept at the low level |
| `tone` | text | `clear and direct` | |
| `narrator` | text, up to 200 characters | none | Who tells the story: a character the whole narration speaks as, such as `a deadpan nature documentary narrator`. A funny narrator jokes only about what the brief, the research or the photo captions support, and never at the expense of the people in the photos. Pair it with a `voice.name` that suits them |
| `pacing` | `slow` \| `balanced` \| `fast` \| `punchy` | `balanced` | How fast the picture changes and how much narration the video carries. The screen changes with every beat, about every 6.5 s (`slow`), 5.5 s (`balanced`) or 4.5 s (`fast`); a 60-second balanced video has about 10 shots. `balanced` aims for 145 words per minute of video (allowed 130-170); `slow` aims for 115 (100-135) and leaves room for the picture, good for short showcase cuts; `fast` aims for 160 (145-175); `punchy` cuts about every 2.5 s (4 s at most) and talks almost without a break, 165 (140-180), for Reels, Shorts and TikTok |
| `platform` | `reels` \| `shorts` \| `tiktok` | none | Made for Instagram Reels, YouTube Shorts or TikTok. Brings its own defaults, each of which the brief can still set: `format: 9:16`, `pacing: punchy`, `captions: true`, `cold_open: true`. The video opens on a settled hook (the feed autoplays the first frame and shows it as the cover), the intro screen shortens to 1.5 s, the motion is quicker, and on 9:16 all text stays clear of the app's buttons and captions ([Limits](limits.md#on-screen-text)) |
| `brand.colors` | up to 3 `#rrggbb` | none | Accent, background, text |
| `brand.logo` | path | none | Copied into the run folder, shown in a corner |
| `theme` | `default` \| `dark` \| `brand` | `default` | [Match visuals](templates.md), keep a dark background, or customize brand colors. Explicit colors take priority. |
| `cta_url` | text, ≤60 | none | Shown small under the closing call to action, and on the intro screen when there is no `website` |
| `intro` | `title` (≤40), `tagline` (≤80, optional) | written by the `scenes` agent | The intro screen's words, used exactly as written. Briefs that supply their own `scenes` get an intro only when this is set |

Medium pauses after the script. Edit `runs/<run>/script.json` if you like, then run `reelhive approve runs/<run>`.

## High adds

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `scenes` | list of 1-40 scenes | planned by the `scenes` agent | Each scene: `index`, `template`, `text` (per template, see [templates.md](templates.md)), `narration`, optional `feature`, `duration_override` (0.5-180 s), `voice_override` (gender, accent, speed), `visual_request` (`kind`, `image`, `clip`, `route`, `region`, `prompt`), `hold` (0-3 s of stillness after the voice), on `image-full` / `screenshot-pan` a `layout` (`center`, `split-left`, `split-right`), and on `photo` a `motion` (`push_in`, `pull_out`, `pan_left`, `pan_right`) |
| `captions` | true/false | `false` | Word-by-word captions: the narration in short phrases below the content, each word lighting up as it is spoken. Timed from the recorded voice (Kokoro's word timestamps), so they also work with `narration: false` for videos that autoplay muted. With narration on, every video also gets `video.srt` and `video.vtt` subtitle files and a selectable subtitle track, whatever this setting |
| `frame_review` | true/false | `false` | Send one rendered frame per shot to the review provider for an art director's review. The local layout checks always run; this adds a vision model's judgement and sends the frames (which can show your product). Skipped with Copilot |
| `narration` | true/false | `true` | Mix the voice-over in. Off still voices each scene to time it, but the video has no voice |
| `cold_open` | true/false | `false` | Open on the hook and show the intro screen after it. Off, the video opens with the intro screen |
| `sound_effects` | true/false | `true` | Let the sound designer add a few quiet effects (a whoosh on a key cut, a click as the camera lands on a control, a chime on the call to action) only where the picture earns one: at most one per started half minute, often none. Off skips it |

High pauses twice: after the script (`reelhive approve runs/<run>`), and after the scenes are prepared, so you can review and approve every image (`reelhive approve-scenes runs/<run>`). In between, `reelhive regen runs/<run> --scene 3 --note "..."` redoes one scene and `reelhive preview runs/<run> --scene 3` renders it alone. The UI does the same with buttons. See [examples/briefs/high.yaml](../examples/briefs/high.yaml).

## Example

```yaml
level: low
audience: Platform engineers at mid-size SaaS companies
storyline: Cloud bills grow silently. CostHive finds the waste in minutes.
features:
  - Scans every region in one command
  - Flags idle and oversized resources
  - Exports a fix-it report
duration: 60
format: "16:9"
voice:
  gender: female
closing: Try CostHive free on GitHub.
visuals:
  url: http://localhost:3000
```

### Website styling

`website_style` defaults to true. During the existing website visit ReelHive measures heading weight and font category, button radius, accent, page background and heading color. The result travels with new cuts in `site-style.json`. Brand colors take priority. The renderer uses bundled Inter, Source Serif 4 or Roboto Mono, without copying proprietary web fonts. Disable **Match website typography and styling** in Style & brand to keep the media palette and standard type.

### Directing styles

Choose a directing style in **Style & brand**, or set `directing_style` in the brief. Brand colors and measured website typography keep priority. Fast social cuts cap entrance times and still open on a settled frame.

| Style | Direction |
| --- | --- |
| `classic` | Original balanced transitions and camera movement |
| `minimal` | Clean gradient, short fades, fine marks, restrained movement |
| `cinematic` | Longer transitions, deeper camera moves and wider accent rules |
| `saas_launch` | Faster entrances, brighter glow, bold headings and quick horizontal moves |
| `documentary` | Serif typography, quiet dissolves and gentle pans |
