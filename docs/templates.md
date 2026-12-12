# Templates

Every scene uses one template. Limits are enforced three times: by the agent's structured output (it retries until the text fits), by the critic's hard checks, and by the renderer as a last guard. They come from `src/reelhive/schemas/scene_spec.py`.

| Template | Used for | Fields (max characters) |
| --- | --- | --- |
| `hook` | Opening line, problem statement, any typography-only beat | `headline` (48), `subline` (80, optional) |
| `feature-card` | One feature per card | `label` (4, e.g. `01`), `headline` (40), `body` (110, optional) |
| `problem` | The pain before the product, in muted tones | `headline` (48), `subline` (80) |
| `stat` | One big number with a supporting line; a leading number counts up as it arrives | `headline` (20, e.g. `~30% wasted`), `subline` (80) |
| `bullets` | A headline and a short list | `headline` (48), `items` (1-5, each ≤70) |
| `offer` | What it costs: the price large in the accent colour, an earlier price struck through beside it | `headline` (40, the product or deal), `price` (12, e.g. `$89`), `was` (12, optional), `subline` (60, optional) |
| `photo` | One of the user's photos across the whole frame, under a slow camera move for the whole shot; photos dissolve into one another. For stories told through photos | `headline` (48, optional: a place or a punchline, low in the frame over a soft shade), `subline` (60, optional); `motion` (`push_in`, `pull_out`, `pan_left`, `pan_right`) |
| `review` | A customer's words in quotation marks, under their stars (drawn, half stars included) or an accent mark | `headline` (120, the quote), `subline` (40, who said it), `rating` (0-5, optional) |
| `cta` | The closing call to action | `headline` (60, usually the closing message), `subline` (60, optional), `url` (60, set from the brief, shown small below) |
| `image-full` | A provided or generated image on a raised card, with its headline | `headline` (48), `subline` (80); `layout` |
| `screenshot-pan` | A full-page screenshot in an optional browser or phone frame: the page first, then a close-up of the scene's region or a gentle pan | `headline` (48), `subline` (80); `layout` |
| `intro` | Not a scene: the 3-second product reveal with no narration that opens the video (or follows the hook with `cold_open`) | `title` (40, the exact product name), `tagline` (80, optional), `url` (60, set from the brief, shown small) |
| `credit` | Not a scene: the "Made with ReelHive by Mr.D" end card (1.5 s) or corner badge | fixed text |

Product scenes take a `layout`: `center` (the device above its text, for the first full view), `split-left` or `split-right` (the device on one side, the explanation on the other). On 9:16 a split stacks, with the text left-aligned. Every scene can also take a `hold` of up to 3 seconds: the settled frame stays after the voice ends so it can be read. The closing scene always settles for a second and stays on screen under the credit.

Any scene that resolved a visual is drawn with the image layout, whatever its template (except `photo`, which is its own full-frame layout), so a `feature-card` with a screenshot shows the screenshot with its headline. A scene whose image could not be resolved falls back to `hook`.

With `captions: true`, a caption band takes the bottom of the frame for the whole video and every shot is laid out in the space above it; the layout review checks that nothing enters the band.

All shots share one motion language: elements arrive in reading order with a gentle spring, and the cut between two shots is chosen from what meets there (the device travels from one product shot to the next; the closing and the intro settle into place; everything else pushes through). Type comes from one scale (Inter, bundled with the renderer), so headlines, supporting text and labels keep the same hierarchy in every shot.

Every template sizes itself from the frame, so the same spec renders at 16:9 (1920×1080), 9:16 (1080×1920) and 1:1 (1080×1080). The default theme matches the visuals selected for the video. ReelHive samples the logo, images and clip posters locally and saves one palette in `spec.json` for the whole edit. A colored logo sets the accent. Otherwise a color repeated across shots takes priority. Light shots tend to produce a light backdrop. With no visual references the original dark palette remains.

Choose `dark` to keep a dark backdrop or supply `brand.colors` to set the accent, background and text in that order. Explicit colors take priority. Cards and secondary text inherit those colors. The renderer adjusts type shades for contrast while keeping the original accent on solid shapes. Source images and clips keep their own colors.

Prices, quotes and ratings in `offer` and `review` must come from the sources: the brief or the product data research read on the website. The critic's `claims` check fails anything else, and the fixer copies the source's words or changes the template.

That makes eleven scene templates, plus the intro and the credit. To add one, see [adding-a-template.md](adding-a-template.md).

### Scene continuity

The director can set `continuity` to `auto`, `clean` or `overlay`. Automatic carries an adjacent still behind a text explanation, with soft focus and a gentle camera push. Intros break the sequence. A video clip is never replayed as a still. High customization exposes **Slide background**. A screenshot close-up dims everything outside the measured focus area.

### Animated walkthroughs

Select a still in the scene editor, choose **Point** or **Click**, and place the target on its full image. The coordinates in `pointer` are fractions of its width and height. Automatic points to a measured close-up when available. Choose **Scroll** to move down a tall capture or **No pointer** for an uncluttered close-up. Clicks animate over a still and never interact with the live page. Supply the resulting screen as the next shot to show a state change. Clips retain their own motion.
