# Visual and branding styles

Show the realtor this menu (with the preview sheets) and let them pick a style, a colorway, and a font. Generate with `scripts/build_style.py` (HyperFrames HTML) after the preview frames are approved.

```
python scripts/build_style.py <zoomwave|cleantypo> <project-dir> [--accent HEX] [--accent2 HEX] [--display FONT] [--body FONT]
```
The script writes `index.html`; it expects `assets/aroll_demo.mp4` (the A-roll) and `assets/broll_full.jpg` (full-screen b-roll). It is a working template: copy it and edit segment times, copy, and media for each real job (the demo hard-codes a 9 s excerpt). Always run `npx hyperframes check`, snapshot, and view frames after generating.

## Style 1 - Zoomwave (kinetic typography, zoom-out)
Reference: talking-head real estate reel with expressive per-keyword type, inset stickers, red check chips.
- A-roll: starts at 120% and zooms OUT to 100% on every A-roll segment, so each beat feels like a reveal.
- Keywords: mixed type per word (heavy display with colored glow, italic serif accent, plain bold white), a small kicker line above the hero word. 1-2 keywords per sentence, never full captions.
- Cards: sticker-style card with white dashed border, slight tilt (-2 deg), pops in with back-ease; caption under it.
- Transition (every A-roll <-> b-roll change): zoom punch (incoming element scales 1.25-1.35 -> 1.0 in 0.3 s) with a 0.1 s white flash.
- Colors: accent (glow) + accent2 (serif accent). Default magenta #E040FB + yellow #FFE600.
- Fonts: display = Archivo Black (also: Oswald, League Gothic, Montserrat), accent = Playfair Display italic, body = Inter.

### Zoomwave v4 (use this one): hook behind the head, everything else in front, never on the face
The speaker keeps the original size and framing. Only the HOOK words (first ~2 s) sit behind the head; every later word is in front of the speaker, placed automatically in the free zone below the chin.
Pipeline per job:
1. `npx hyperframes remove-background aroll.mp4 -o cutout.webm` (about 2.7 fps on CPU; a 40 s clip takes about 7 min).
2. `python scripts/facemap.py aroll.mp4 faces.json` (OpenCV Haar, needs `opencv-python-headless<5`): face box per 0.25 s.
3. `python scripts/build_zoomwave.py <project> --faces faces.json` (needs `fonttools` and `brotli`). Edit the `words` list: `(text, start, end, color, mode, connector)` where mode is `behind` (hook only) or `front`.
- Behind (hook): letters are sized to fill the band between a 120 px top margin and the top of the head, width kept inside the frame with 40 px margins. Baseline sits `--overlap` px (default 18) inside the head top and always above the face box. Keep the hidden share under about 20% (the checker prints it).
- Front (everything after the hook): the zone is the area below the padded face box (face bottom estimated as y + 1.15h, plus 28 px margin) down to y=1500, above platform UI. Font size is the largest that fits that height and the frame width; the script asserts the rectangle does not overlap any face box seen during the word's time window (plus 0.3 s each side) and fails loudly if there is no room (fewer than 90 px).
- A small connector word sits above the front hero; a serif-italic accent word sits just below it (kept off the connector row so they never collide).
- Layers: A-roll video (audio) < behind words < cutout video < cards, split video, b-roll < front words < flash.
- Animation (cloned from the reference reel): connector fades in 0.12 s first, then the hero pops 1.45x -> 1x with blur 14 -> 0 and slight rotation in 0.16 s (power4), then drifts 4% larger; accent slides in from the left with blur; cuts get a punch (incoming element from 1.3x) and a short white flash. Colors alternate white glow / accent glow / accent2 glow.
- Speaker is never scaled in v4 (the user wants the framing fixed).

## Style 2 - Clean typo (minimal professional)
Reference: clean minimal reel edit with hierarchy type, glass chips, viewfinder corners.
- Type hierarchy: tiny light white connector word above one heavy accent-colored hero word (about 3.5:1 size ratio); soft accent glow, no hard outlines.
- Cards: dark glass panel, accent hairline border, big accent number, light sub-label, underline that draws on.
- Chips: translucent red/accent glass notification for warnings or requirements ("direct deposit required").
- Viewfinder corner brackets as a quiet frame; A-roll gets only a slow 5% push-in.
- Transition (every A-roll <-> b-roll change): accent-colored bar wipes up across the frame in about 0.4 s while the b-roll slides in (expo ease).
- Colorways: Lime #D6FF3D (default), Gold #E0B25A, Coral #FF5A4D, Sky #4DB8FF, White #FFFFFF; or the realtor's logo color.
- Fonts: display = Archivo Black, Playfair Display, Oswald, Montserrat, Poppins, League Gothic; body = Inter (light 300). Non-"Black" display fonts are rendered at weight 800 automatically. Any other font needs an `@font-face` file in `assets/fonts/`.

## Shared layout rules
- A-roll segment: full screen. Square b-roll: split 50/50, card or b-roll on top, speaker in lower half (A-roll scaled/translated and clipped with `clip-path: inset(270px 0 690px 0)` at `y: 690`). Full-frame b-roll: covers everything, no A-roll shown, voice continues.
- Keywords sit in the chest zone (y about 860-1200 of 1920): inside the safe zone and off the eyes.
- Cards are generated in HTML from the script's own numbers (price, rate, size). Animation stays minimal: one fade/slide or pop, one underline draw, no looping motion.
- Known limits: keywords sit in front of the speaker; "behind the subject" needs a person cutout via `media-use`. The demo uses a placeholder for stock b-roll until the user approves downloads.

## Neon-glass graphic cards (generated in HTML, transparent overlays)
`scripts/build_cards.py <outroot>` generates 1200x1312 animated cards (neon green glow border, dark green glass panel, lime pills, SVG icons). Card types: `vs` (numbered title, headline pill, two panels with VS, strike-through old price, arrow, new price pills), `steps` (icon badge title, icon rows, closing pill), `stats` (title, subtitle, three icon tiles, stat strip). Edit the `CARDS` dict for content; never invent numbers, take them from the listing or the script.
- Each card is its own HyperFrames project; render with `render --format mov` (ProRes 4444 alpha, about 200 MB for 5.5 s) or `--format webm` (alpha, smaller) and place it over the A-roll or B-roll. Entrance: card scale 0.82 -> 1 with back ease, then staggered pieces (badge pop, title blur-slide, rows slide, pills pop, strike draws via background-size, arrow bounce), slow push at the end.
- Draw strike-throughs as a text background (animated `background-size`), not as an overlapping element, or the checker flags the text as occluded.
- Card types added: `focus` (badge title, pill, big-number panel, two chips) and `chart` (animated line that drops off a cliff). Cards used inside a video are rendered as alpha WebM (`render --format webm`) with the `VIDEO` dict (slot seconds, speed factor; the whole timeline is a non-paused child timeline with `timeScale(speed)` so animations finish inside short slots) and placed by `build_full.py`: split slot = top half over a dark green backdrop, full-screen slot = centered over a dark green gradient. Take every number from the script; never invent data.

### Mixing rule (never use one device for the whole video)
Alternate A-roll with: neon cards (at most 2-3 per 40 s), real B-roll (full-screen with lime caption pills at y~1250, or split top half with a pill at y~740), front/behind typography on A-roll, and zoom emphasis on the A-roll (punch-in, zoom-out settle, pulse). `build_full.py` takes `SPLITS`, `FULLS` (kind `card` or `vid`) and `ZOOMS`. Rule: every zoom must return to scale 1.0 before any front word or its connector appears, because front-word zones are computed from the unscaled face box. Stock B-roll is downloaded only with the user's explicit approval (file, source, size), converted with `scale=-2:H,crop=W:H,fps=30,-g 12`.


## Studio Cut (`studiocut`)
Cloned from a reference talking-head edit (light-leak open, bloom into paper cards, punch back to the speaker).
- **Open:** a warm light leak sweeps across the frame in the first second while the footage pushes in (zoom-out from 1.13 to 1.0).
- **Transitions:** instead of the white flash, a soft white-cream bloom rises over 0.24 s into the cut and clears over 0.6 s. Every cut back to the speaker gets a zoom punch (an editable zoom block, so it shows on the timeline and in the Zoom keyframes).
- **Cards:** warm paper background, soft bokeh blobs, dark type, translucent white card (no neon glow). Captions pill is cream.
- **Grade:** moody and warm by default (exposure -0.08, contrast 1.08, saturation 0.94); the realtor can change it in Light and color.
- **Keywords and cards (cloned from the reference):** keywords are gold Title-case words with the `connector` as a white italic serif lead-in; small white captions (four words) on the chest, hidden while a keyword shows; cards add a big faded chapter number, four coloured sticky bars that slide in and three orange icon tiles that pop in under the card.
- **Fonts:** Montserrat headline, Playfair Display accent.
The bloom and the light leak are fixed effects; the zoom punches, text, grade and everything else are editable in the Edit tab.


## Neon Pulse (`neonpulse`)
Cloned from a second reference (a talking-head edit in a dark green room with a neon line, warm flash cuts and an on-screen chapter counter).
- **Neon swoosh:** a glowing curved line in the accent colour draws across the lower frame at the start of every scene and fades after about 2.4 s.
- **Cuts:** a short warm flash (orange-white, 0.1 s in, 0.34 s out) on every cut to or from a card or B-roll, plus a zoom-in punch on the scene that follows.
- **Chapter counter:** a glass pill top left with a dot and a number (01, 02, ...) that ticks up on each cut.
- **Grade:** teal-dark and a little punchier by default (exposure -0.1, contrast 1.1, saturation 1.06, hue -4); editable in Light and color.
- Keywords are neon-lime (#e4ff2a) with a glow; the `connector` is a white lead-in line; a stack of four green glass app tiles pops in beside the speaker (on the emptier side) at every second chapter change; cards are the dark glass cards.
The swoosh, flash and counter are fixed effects; zooms, text and grade stay editable.


## Four more cloned styles (`scripts/style_pack.py`)
Each one is a look-and-motion recipe taken from a reference edit; zoom, text, grade and everything else stay editable in the Edit tab, while the transition effects below are fixed.
- **Violet Pop (`violetpop`), cloned from a purple-studio explainer:** violet light washes the frame from the top-left; keywords become compact white-on-purple glowing pills under the chin; the `connector` is a thin lowercase white label; three numbered glass orbs (1, 2, 3) sit on the chest as a pyramid and pop in at the cuts; cards are white with a big purple wave and outlined purple numbers; no continuous captions; quick white cuts. Not possible: the topic logo beside the card number (no logo source) unless the brand logo is supplied.
- **Podcast Gold (`podcastgold`), cloned from a podcast edit:** the speaker stays in a warm walnut-studio look with a soft vignette; **full captions are on by default**, in small white serif type, three words at a time, over the chest; keywords and hooks are white serif phrases in normal capitalisation (write `onscreen` text as "Not a bank", never all caps; put a short italic lead-in in `connector`); stock and photo B-roll (`broll_full` / `broll_split`) never run full-bleed: they sit in a rounded frame on a cream card with the captions over the frame's lower part, and keywords on B-roll scenes are not pills (the captions carry them). Plan B-roll cutaways every 8-12 s. Cuts are quick, with a very short cream dip.
- **Noir Doc (`noirdoc`), cloned from a documentary edit:** dark teal-black grade with warm highlights; **captions are on by default** (small white type, four words at a time, no caption while a title is showing); keywords become small wide-tracked white titles (uppercase, at most 3 words, with a lead-in in `connector`); scenes with `"look": "mono"` (speaker kinds only) fade to black and white for emphasis, so give about one scene in four a title and `look: mono`; B-roll goes in `broll_split` (footage on top, you below) or `broll_full`, about every 8-12 s; cuts use a soft white fog (0.28 s in, 0.7 s out) and a heavy vignette. Not built: the motion-blur whip, the diagonal inset window and the yellow highlighted caption word.
- **Cyan Tour (`cyantour`), cloned from a property-tour reel:** keywords are big cyan words with a 3D glow (stacked extrusion shadows); a keyword that is only a number ("17,000", "$2,000") counts up from 0; the `connector` becomes a small white label next to it ("square feet", "Lexington"); stock and photo B-roll (aerials, interiors, street) arrive out of a motion blur and leave into one, with a cyan whip streak on each cut; your brand name (brokerage, else agent) sits top-left and your handle bottom-left all video; a white flash ends the reel. Plan B-roll every 6-10 s and short scenes (2-4 s). No continuous captions. Keywords turn in real 3D (depth layers, perspective); rounded photo tiles made from your B-roll float beside the speaker on every other keyword (above the head when the speaker fills the frame), never over the face.

## Icon tiles
Neon Pulse and Studio Cut show icon tiles. The builder picks each icon from what is said in that part of the video (speech, labels and on-screen words) with `scripts/icons.py`; add a topic by adding an entry to `ICONS` and `RULES` there.
