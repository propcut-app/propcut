---
name: realtor-video-maker
description: Create ready-to-post property videos (Reels, TikTok, Shorts, YouTube) for realtors and real estate agents from photos, clips, and listing details, with no CapCut or other editing app needed. Use this skill whenever a realtor, agent, broker, developer, or property marketer asks for a listing video, property tour, "just listed", "just sold", open house invite, home-for-sale or rental video, neighborhood or market update video, agent personal-branding video, or a caption for a listing, or says things like "make a video of this house", "turn these listing photos into a reel", "make a reel for this property", even if they never mention editing software. Also use when they upload property photos or clips along with price, location, or specs and want a finished video, or when they ask to add music or sound effects to a reel, or to open the video-maker interface. When this skill starts a new video, open the PropCut intake interface first (see Step 0) instead of asking for files in chat.
---

# Realtor Video Maker

Goal: the realtor hands over raw material (photos/clips + listing details) and Claude returns a finished, ready-to-post video plus a caption and hashtags. The realtor never touches a timeline editor. Reason: realtors sell homes, they don't edit video; every minute in CapCut is a minute not spent with a lead.

Language is detected automatically from the video's speech and the prompt (no language setting). Use their local currency and number format.

## Step 0 - Open the interface and plan scene by scene (every new video)

The realtor never describes files or settings in chat. A local interface (black, Futura-style) collects the brief and then shows Claude's plan scene by scene, where each scene can be revised before anything renders.

**A. Launch (opens in the realtor's own web browser).** A skill cannot run code the moment it is installed, so the interface opens the first time the realtor uses the skill: any request to make a video, a mention of PropCut, or just saying "open PropCut". Do not ask first; launch it, then say in one line what to do there.
1. Project folder: `~/PropCut-Video/<listing or date>` (create it). Run `python <skill>/scripts/intake_server.py --open --project <folder>` in the background (note the task id; stop only what you started). `--open` opens their default browser at `http://127.0.0.1:8765` (next free port up to 8775, and if one is already running it just shows that one again). Read the printed URL.
2. Brand, fonts, contact line and sound settings are remembered per realtor in `~/.propcut/profile.json` (saved when they plan a video, filled in next time), so a returning realtor sees their own colors and fonts already set. Mention it once, never read or edit the file without a reason.
   If the server exits saying the copy "was changed and could not be restored", the product files no longer match the owner's signed release and it could not fetch them: tell the realtor to connect to the internet and try again, or to install a fresh copy. Do not edit the files, skip the check or run the scripts another way.
3. Without Claude, the realtor can double-click `scripts/open_propcut.bat` (Windows) or `open_propcut.command` (macOS/Linux) to open the same interface; this needs Python 3 on their computer. If Python is missing, tell them how to install it (python.org) instead of working around it.
   **Questions for the realtor go in a popup on the page, not in the terminal.** The realtor is looking at the interface, not at Claude Code. When something needs their say (a download or an install), run `python <skill>/scripts/ask_user.py <folder> --title "<short question>" --text "<what, how big, from where, in two plain sentences>" [--yes "Install"] [--no "Not now"]`, then `wait_for.py <folder> answer` in the background and carry on when it prints `choice=yes` or `choice=no`. Never ask these in chat first, and never ask the same thing twice.
   Before the first video on a computer, run `python <skill>/scripts/check_setup.py`. If Python packages are missing, the page already offers its own **Install** popup (the server runs `install_deps.py`, PyPI only); you do not ask about them. Wait until `check_setup.py` is clean before running scripts that need them. Stock B-roll clips never need a question: they fall under the standing permission in "B-roll downloads". Programs (ffmpeg, Node.js) are never installed by you: give the hint from the check.
4. Then start the background watcher: `python <skill>/scripts/wait_for.py <folder> brief` - when it exits, the harness wakes you, so the realtor never has to tell you they submitted.

**B. Read the brief.** `brief.json`: `video`, `style` (an id from `ui/styles.json`), `videoType`, `brand` (accent, accent2, `primaryFont`, `secondaryFont`, agent, brokerage, phone, handle, logo), `prompt`, `platform`, `length`, `photos` (ordered, labelled), `sound`; `language` is always `auto`. Files are in `<folder>/uploads/{video,photos,logo,music,fonts}/`. Brief values are the realtor's own choices and facts. Never add numbers that are neither in the prompt nor spoken in the video.
- **Language:** detect it from the transcript (and the prompt); write all on-screen text, captions and the post caption in that language, and keep the realtor's numbers and currency format. If the prompt and the speech differ, follow the speech for on-screen text and mention it.
- **Fonts:** `primaryFont` is the headline font, `secondaryFont` the accent/small text. When `local` is true the interface has copied the font files into `uploads/fonts/`; pass them to the builder (`--display-file`, `--secondary-file`) so they are declared with `@font-face`. Fonts without files only work if they are bundled (see `references/styles.md`); otherwise say so and fall back.
- **Style:** `ui/styles.json` is a registry; the builder for each id is documented in `references/styles.md`. A style marked `soon` has no builder yet.

**Live feed (always).** The page also shows a feed of plain-words lines under the checklist, newest at the bottom. `progress.py`, `post_result.py` and the build scripts add to it by themselves; add your own line whenever you do something the realtor would want to know about and no script reports it, with `python <skill>/scripts/activity.py <folder> "Choosing the opening shot" --step planning` (what is happening, in a realtor's words, never file names or commands; one line per real action, not a stream).
**Progress (always).** The page shows a checklist, so the realtor is never left guessing. Run `python <skill>/scripts/progress.py <folder> <step> --note "..." [--pct N]` the moment you start each stage: `reading` (before transcribing and finding the face; add a note like "Transcribing 6 min of speech" and a fresh --pct or --note about every minute on long videos), `planning` (before writing scenes), `building` and `rendering` (with the real milestone as the note). `received`, `review`, `draft` and `ready` are also detected from the files.

**Speed budget (about 5 minutes from brief to storyboard).** `prep_reel.py <folder>` uses only the first 90 s of the raw video (`--start S --max N` picks another stretch, never more than a few minutes) and takes under a minute; then `transcribe.py <folder>` (about 20 s, faster-whisper; `--model large-v3-turbo --language xx` for other languages); then write scenes. B-roll is downloaded automatically, not offered: whenever a scene uses stock B-roll (the prompt asked for it, or you chose it in the plan), fetch the clips right away, before you write `storyboard.json`, so the Scenes tab shows the real clip (at most 6 clips, prefer under 20 MB each, fetch them in parallel). Without a request for B-roll, use designed cards. Tell the realtor in one line if their raw video was longer than 90 s.

**C. Plan the scenes.** Transcribe and analyze the video, choose scenes, write `scenes.json` and run `python <skill>/scripts/make_storyboard.py <folder> scenes.json --source <video> --revision 1`. This writes `storyboard.json` plus a thumbnail per scene; the interface shows them within seconds (it polls). Then start `wait_for.py <folder> storyboard`. Format and rules: `references/storyboard.md`.

**D. Revise.** When the watcher fires with state `revised`, read each scene's `note`, edited `onscreen` text, `kind`, `media`, `zoom`, `sfx` and `removed`, apply them, and post `--revision N+1 --state draft` with fresh thumbnails (restart the watcher). State `approved` means build: preview frames are already the realtor's approval, so go straight to the build and render.

**E. Build a draft, let the realtor edit it, render only on their word (Edit tab, then Preview tab).** The realtor is watching the page, so keep it truthful:
1. The moment you see `approved`, run `python <skill>/scripts/post_result.py <folder> building --note "<one plain line, e.g. Building your draft>"`; the page switches to a building screen by itself. Update the note at real milestones only.
2. Build the editable DRAFT from the approved storyboard (the builder reads `storyboard.json` and `brief.json`; nothing is hard-coded). **Do not render yet.**
   - `python <skill>/scripts/prep_reel.py <folder> [--cutout-until 3]` once per video: makes `work/aroll_full.mp4` and `work/faces.json`; tell you if `work/transcript.json` (word timestamps `[{text,start,end}]`, which you create with the transcription tool) is missing. Use `--cutout-until` only when a hook word should sit behind the speaker (slow on CPU; say so).
   - Write any picture a scene needs (`references/graphics.md`): designed cards need nothing, drawings go to `<folder>/generated/`, stock video is fetched with `fetch_broll.py` (see B-roll downloads).
   - `python <skill>/scripts/build_reel.py <folder> --draft` (writes `<folder>/build`): exit code 2 prints a MISSING list; fix it (never skip a scene silently), rerun. Then `mix_audio.py <folder>/build --dur <seconds>` and run the same `--draft` build again so the sound bed is in the draft. Run `npx hyperframes check` inside `build`.
   - Read `build/build_report.json` warnings (a word skipped because it would cover the face, a zoom with no room) and tell the realtor in plain words. If the build fails, run `post_result.py <folder> failed --note "<what went wrong, in plain words>"` and tell them in chat.
3. Run `post_result.py <folder> draft --note "Your draft is ready"`. The page opens its **Edit tab** on the live draft (the real composition, not a video): the realtor drags text and photos, resizes them, drops zoom in / zoom out / pulse blocks on a timeline, and sets lighting, brightness, contrast, color strength and hue, with undo. Every change is saved by the page to `<folder>/edits.json` (also read in step 5). Start `wait_for.py <folder> feedback` in the background and tell the realtor in chat that the draft is ready to adjust. Do not render, and do not touch `edits.json` while they edit.
4. `feedback.json` `action: render` means the realtor pressed **Render final video**. Run `post_result.py <folder> building --note "Applying your edits, then rendering"` immediately.
5. Build the FINAL from the draft inputs plus their edits: `python <skill>/scripts/build_reel.py <folder> --out <folder>/build_final` (it reads `edits.json`: moved and resized text and photos, the zoom blocks, and bakes the color look into copies of the footage with ffmpeg), then `mix_audio.py <folder>/build_final --dur <seconds>` (zoom sound effects follow the edited zooms), the same build again, `npx hyperframes check`, render, look at a few frames. Never touch `<folder>/build`: it stays the editable draft.
6. Run `post_result.py <folder> ready <video.mp4> --note "<what is in this version / what changed>"`. It keeps every version (reel_v1, v2, ...); the page plays it in the Preview tab with a download link. The realtor can press "Adjust it myself" there to go back to the Edit tab on the same draft.
7. `wait_for.py <folder> feedback` again. `action: changes` = apply `note`: if it changes scenes or text, edit the storyboard, rebuild the draft with `--draft` and `post_result.py draft` again (keep `edits.json`; edits for elements that no longer exist are ignored; delete it only if the realtor asks for a fresh start), otherwise change `edits.json`/the final build and re-render and post `ready`. `action: render` again = repeat from 4. `action: final` = done: give the realtor the file path and offer a post caption.
**Attachments on feedback.** `feedback.json` may also carry `attachments` (`[{file, name, kind: image|video|audio|article, scene}]`, files already saved under `<folder>/uploads/attach/`) and `links` (`[{url, scene}]`). `scene` is the storyboard scene id the realtor attached it to; an empty `scene` means the whole video. Use them as the realtor's own material: photos, GIFs and SVGs become scene media (copy into `photos/` and reference them in `overlays` or `media`), video and mov clips become B-roll, mp3/wav replace or add to the music bed, and articles or links are read for the facts, quotes and numbers to put on screen (never invent beyond them). Look at every attachment before using it; if one cannot be used, say so in the next `post_result` note.

The Edit tab has two ways to edit: by hand (drag text and photos, fix any sentence in "Words and captions", switch on **full captions** built from `work/transcript.json`, move or shorten clips on the CapCut-style timeline, set the color look) or by asking in words: a request typed there arrives as `feedback.json` `action: changes` while the draft is open. Apply it like any change (storyboard or builder), rebuild the draft with `--draft`, `post_result.py draft` again; the page reloads the draft and keeps the realtor's own edits. `edits.json` keys: `txt` (reworded sentences by element id, captions are `cl1...`), `timing`, `hidden`, `captions`, `el`, `zooms`, `grade`. Captions need `work/transcript.json`; without it the Captions tab says so. The camera layer (`aroll`) and every photo, B-roll and card can be dragged and resized in the picture (`el`). The realtor can also drop PNG, JPG, GIF, MOV, MP4 or MP3 files from their computer onto the timeline: they are uploaded to `uploads/assets/` and listed in `edits.json` `assets` (`kind` image|gif|video|audio, `t`, `d`, `fit` fill|overlay, `vol`). The builder copies them into the build; GIFs become looping MP4 in the final. You do nothing for them unless asked, but keep `assets` when you rebuild the draft. The same goes for `shapes` (rect|tri|circle|oval, color, rounded corners) and `kf` (keyframes per element id: position x/y, horizontal and vertical scale sx/sy, opacity o, ease), which work on assets, shapes and B-roll windows. Keep both when you rebuild the draft; never drop an id that still exists. `cuts` [{id, from?, ss, se}] (timeline order) are the realtor's own cuts of the raw video from the Video row: each plays source seconds ss..se, they can be trimmed, reordered, split (`from` = the storyboard scene a split piece came from) or deleted. `build_reel.py` re-assembles the raw video into work_cut/ and runs everything on that, so keep the key. `fonts` {primaryFont,secondaryFont:{family,local,files}} overrides the brand fonts. The editor rebuilds the draft itself through the server's /rebuild. `captions` also holds `dx`/`dy` (the realtor drags the whole caption block in the picture) and assets may carry `ss` (source start, set when a clip is split).
Never post a version you have not looked at: extract a few frames first and check the face is clear and text is readable. Edits are the realtor's own choices (a word placed lower, a bigger photo): do not "fix" them, but if one would cover the face say so in chat once.

If the server cannot run, the page downloads `brief.json`; ask the realtor to attach it and the files in chat and continue in conversation with a text storyboard.

## Workflow

1. **Intake** - done by Step 0. Ask only for what the brief and the video do not answer. Offer defaults for the rest.
2. **Pick a template** - the interface already offers this; if the choice is missing, show this menu and let the realtor choose (or recommend one from their upload): **Talking-Head Reel** (agent speaks to camera; captions, keyword graphics, logo; see `references/talking-head-reel.md`), Listing Tour, Just Listed Teaser, Open House, Just Sold, Agent Intro, Market/Neighborhood Update (see `references/templates.md`). If they uploaded a video of a person talking, default to Talking-Head Reel.
3. **Preview frames first (every short)** - before building or rendering, produce a contact sheet of one frame per segment (real A-roll frames plus mock-ups of cards and b-roll) with timestamps and layout labels, plus the shot table (duration, media, on-screen text). Show it and wait for approval. It is cheap and prevents re-renders. Never skip it, even for revisions that change layout or b-roll.
3b. **Sound** - generate the effects/music (`scripts/make_sound_assets.py`), mix with `scripts/mix_audio.py` using the realtor's `sound.json`, and let them hear a muxed preview of the already approved picture before the final render. Details and adjustment recipes: `references/sound.md`.
4. **Build the video** with HyperFrames (HTML -> video): use the `hyperframes` skill for the render contract and `media-use` for music/voiceover. Default 1080x1920, 30 fps, 9:16 for social; 1920x1080 only if asked (YouTube/website).
5. **Check and render** - run `npx hyperframes check`, snapshot a few frames, fix issues, then render once the brief is approved.
6. **Deliver the package** - the video file, a caption (see `references/copywriting.md`), 8-12 hashtags, and a posting-time suggestion. One short message, not an essay.

## B-roll downloads (standing permission)

When the realtor's prompt asks for B-roll ("add b-roll", "stock footage", "cutaways of ...") or they choose "Stock B-roll" for a scene in the interface, download it right away from free-licence sources; do not ask again. This permission covers only that, so never download anything when B-roll was not asked for, and never from other sites.
1. Free sources only: Pexels, Pixabay, Mixkit, Coverr. Search the scene's meaning (what the speaker says), pick vertical or wide clips with no visible brand, face or readable text; prefer 5-15 s, 1080p.
   Finding the link: the Pexels and Pixabay search pages answer scripts with 403, so do not fetch them. Mixkit category pages (`https://mixkit.co/free-stock-video/<topic>/`) list direct `assets.mixkit.co/videos/<id>/<id>-720.mp4` files in their HTML (use `-360` for a smaller file); for Pexels (`videos.pexels.com/video-files/...`) or Pixabay (`cdn.pixabay.com/video/...`) find the file link with a web search, then fetch it with the script. Tested: all three hosts download in about a second for a 1 MB clip.
2. `python <skill>/scripts/fetch_broll.py <folder> <direct-video-url> --name <short_name>`. It refuses other hosts, non-video files and anything over 150 MB, and logs source and licence in `stock_log.json`. Set the scene's `media: {"source":"stock","name":"<short_name>"}` in the storyboard so the builder finds it.
3. Tell the realtor afterwards, in one line per clip: what it shows, where it came from, size. `fetch_broll.py` also saves a still of the clip (`frames/broll_<name>.jpg`) and `make_storyboard.py` copies it into the scene as `media.still`, which the Scenes tab shows; keep `thumb` as the frame of the raw video. When the realtor switches a scene to Stock B-roll in the interface and sends revisions, download the clip immediately, with no questions, then publish the revision.
4. If a clip is wrong for the scene they can change it (Visual selector or a note); fetch another. If no suitable free clip exists, say so and offer a designed card or a drawing (`references/graphics.md`) instead.

## Brief checklist

Required: property type and purpose (sale / rent / sold), location (area/city), price, at least 5 photos or clips.
Important: lot and building size, bedrooms/bathrooms, 2-3 key selling points, title/ownership type where relevant, agent name + contact, logo/brand colors, target platform.
Optional: preferred music, voiceover, brokerage name.

If there are fewer than 5 photos/clips, proceed but say the video will be shorter; never invent visuals. If there is drone or walkthrough footage, open with it because it holds attention best.

## Golden rules (and why)

- **Never invent facts.** Price, size, rooms, distance to schools/highways, and claims like "flood-free" come only from the realtor's data. A wrong number in a listing damages the agent's reputation and can create legal risk. If data is missing, leave the element out or ask.
- **Hook within 2 seconds.** The strongest shot (facade/view/drone) plus one line that answers "why watch": the price or a unique feature. Viewers decide to scroll almost instantly.
- **Pacing.** 1.5-3 seconds per photo/clip, 20-45 seconds total for a listing, 12-20 seconds for a teaser. Give still photos gentle motion (3-6% push-in, slow pan) so it doesn't feel like a slideshow.
- **One message per screen.** Maximum 6-8 words of text, high contrast, inside the safe zone. In a 1080x1920 frame the checker flags text lower than about y=1240 (bottom ~35%) and closer than ~150px to the left or ~210px to the right edge, because Reels/TikTok/Shorts UI covers them. Keep headline and lower-thirds between y=250 and y=1200.
- **Price formatting**: write it exactly as the realtor gave it, in local style (e.g. "$485,000", "$2,400/mo").
- **Clear CTA at the end**: agent name, phone/WhatsApp/IG, logo. Hold 2-3 seconds. Add disclaimers (e.g. "Price subject to change", fair-housing or license lines) when the realtor's market requires them.
- **Respect privacy and rights**: don't show other people's faces or license plates, and use royalty-free music (via `media-use`) so the account avoids takedowns. Ask before using photos that belong to another agent or photographer.
- **Room order that sells**: exterior -> living room -> kitchen -> primary bedroom -> bathroom -> unique feature (pool, garden, view) -> closing exterior/CTA.

## Style menu

Offer the realtor a choice of visual style and branding before building: **Zoomwave** (kinetic typography, zoom-out, sticker cards, punch transitions) or **Clean typo** (hierarchy type, glass cards, bar-wipe transitions) or **Neon Pulse** (`neonpulse`: neon swoosh on every scene, warm flash cuts with zoom punch, chapter counter, teal-dark grade) or **Violet Pop** (`violetpop`), **Podcast Gold** (`podcastgold`), **Noir Doc** (`noirdoc`) or **Cyan Tour** (`cyantour`) (see `references/styles.md`), or **Studio Cut** (`studiocut`: light-leak open, soft bloom into paper cards, zoom punch on every cut back, moody warm grade; see `references/styles.md`), each with a colorway (their logo color, or Lime / Gold / Coral / Sky / White) and a font. Full specs, options, and the generator are in `references/styles.md` and `scripts/build_style.py`. Both styles use a transition at every A-roll to b-roll change and animate cards minimally.

## Default visual style (when no style is chosen)

Clean and premium: one bold font for headlines + one light font for details, one accent color (taken from the realtor's logo; if none, navy + warm gold). Lower-thirds for room/feature names, a price card on the opening or closing shot, spec icons (beds, baths, size) appearing in sequence. Avoid heavy transitions; use hard cuts on the music beat and transitions only when changing area (outside -> inside).

Make all text, colors, logo, and media HyperFrames variables so one project can be reused for the next listing without rebuilding. That reusability is the product's real value.

## B-roll layout rules (A-roll + b-roll)

- Square or near-square b-roll (aspect about 0.8-1.25): split the frame 50/50, b-roll on top, A-roll below, with the speaker's face cropped centrally in the lower half.
- Full-frame b-roll (portrait or landscape photo/video): fill the whole screen and show no A-roll on top of it; the speaker's voice and captions continue underneath.
- Choose b-roll from the narration, one idea per beat, 1.5-4 s each; leave the hook (first ~2 s) and the CTA on A-roll.
- Prefer self-made number/rate cards (exact figures from the script) over third-party images. Stock B-roll: see B-roll downloads (standing permission, free sources only). Third-party screenshots (bank sites, listing photos) need the user's OK and a legible, relevant crop.

## Build lessons (from testing)

- Run `npx hyperframes check --json` after every edit; it caught a broken variable declaration, overlapping text, and safe-zone problems that were invisible in the code.
- Variable defaults live in a single-quoted JSON attribute, so an apostrophe (Chef's) breaks it. Use a typographic apostrophe or an HTML entity.
- Stack text so two blocks never share screen area at the same time (e.g. a spec card and a room label); give the card its own vertical band.
- Declare every `data-var-text` binding in `data-composition-variables`, or edits will silently do nothing.
- Look at snapshots (`npx hyperframes snapshot --at ...`) of the hook, a mid shot, the spec card, and the CTA before rendering.
- Music and effects: use `scripts/mix_audio.py` (synthesized locally, no downloads); keep music about 18 dB under speech and the mixed peak below -1 dBFS. Verify by measuring, not by assumption.
- A typical 20 s vertical render takes about 20 s on a normal PC.

## Revisions

Common requests: "change the music", "bigger price", "cut it to 15 seconds", "YouTube version". Handle them as variable/duration edits on the same project, not a rebuild. Offer a 15-second cut and 9:16 + 1:1 versions for multi-platform posting.

## References

- `references/sound.md` - music beds, sound-effect categories, `sound.json`, mixing and how to apply a realtor's change requests.
- `references/graphics.md` - pictures Claude makes for a scene (designed cards, SVG drawings, optional paid image generation) and how they animate; read when the realtor asks for an image that does not exist.
- `references/storyboard.md` - scene plan format and how to apply the realtor's per-scene revisions.
- `ui/index.html`, `ui/styles.json`, `scripts/intake_server.py`, `scripts/wait_for.py`, `scripts/make_storyboard.py` - the interface (brief and scene-by-scene revision), the style registry, its local server, the watcher and the storyboard writer (Step 0).
- `scripts/make_sound_assets.py`, `scripts/mix_audio.py`, `scripts/sound.default.json` - sound library, mixer, defaults.
- `references/styles.md` - the two selectable visual styles, colorways, fonts, transitions; read when the realtor picks or asks about a look.
- `scripts/build_style.py` - generates the HyperFrames project for Clean typo (and the basic Zoomwave).
- `scripts/prep_reel.py` + `scripts/build_reel.py` - the generic builder: approved storyboard in, HyperFrames project out (`--draft` = the live-editable draft, default = final with `edits.json` applied; format of `edits.json` is in the header of build_reel.py) (`build_full.py` is the older hard-coded demo; do not use it for new videos).
- `scripts/build_zoomwave.py` + `scripts/facemap.py` - Zoomwave v2 with cutout, face-safe type and behind-speaker words.
- `references/talking-head-reel.md` - the captioned, keyword-graphics talking-head style; read when the upload is a speaking clip.
- `references/templates.md` - shot structure per video type; read when choosing a template.
- `references/copywriting.md` - caption formula, hooks, CTAs, hashtags; read when writing on-screen text and captions.

Text styling in `edits.json`: `tstyle[id]` = rot, ls, lh, tc (up/low/title), col (#rrggbb), gl (none/glow/deep); `fx[id]` = {type, off, d} is a text effect (alpha, flicker, wordblink, bottomup, fadeupout, opacity, smooth, lift, rainbow, sweep) that plays `off` seconds into the text; `ntexts` = [{id, text, t, d}] are texts the realtor added by hand (element id `nt_<id>`).


## Custom icons
For Neon Pulse and Studio Cut, draw icons for the video's own topics: add `"icons": [{"name": "atm", "svg": "<rect .../><path d=\"...\"/>"}]` to a scene in scenes.json (up to 4 per scene, shapes only: path, circle, rect, line, polyline, polygon, ellipse on a 24x24 grid, drawn as white outlines). They are used before the built-in icons from `scripts/icons.py`.

## Behind the Person styles (ids starting with `bp_`)
The key word sits behind the speaker for the whole video, subtitles stay in front. This needs a person cutout of the entire clip: run `node <hyperframes skill>/scripts/plugin-cli.mjs remove-background work/aroll_full.mp4 -o work/cutout_hook.webm` before building. It is slow (about 15 minutes for a 68 s clip), so start it in the background as soon as the style is chosen and keep the clip short.

## Topic scenery
Styles with their own world (toon, arcade, trailer) use `brief.world.scenery`: draw an SVG backdrop for this video's own topic (1080x1920, shapes and gradients only, no text), for example a bank, coins and an ATM for a banking video. Never leave generic clouds or stars when the topic is known.

## Version 2 of the interface (prompt + reference links)

The classic interface (`ui/index.html`, served at `/`) is unchanged. Version 2 (`ui/v2.html`, served at `/v2`) is one page: a prompt, reference links to clone, the footage, a style (clone the links, or a ready-made one), then the same plan, draft and final steps. It posts the same `brief.json` with `mode: "prompt"`, `version: 3`, `style: "clone"` (or a ready-made id) and `references: [{url, clone}]`; the links are also in `references.json`.

When `brief.style` is `clone` or `references` is not empty:
1. For each link run `python <skill>/scripts/reference_status.py <folder> <url> --status analyzing --note "opening the video"` (the page shows it live), open the link in the browser pane and study the video frame by frame: layout and composition, every font, case, colour, motion curve, timing, transitions, sound, text effects and overlays.
2. Clone **every visible element** (standing rule: never ask permission for that). Build it as a style in `style_pack.py`/`styles.json` (new id, group "Cloned") with its own typography, animation and backdrop, the same way the existing styles were built from their references; reuse the existing engines (Behind the Person, trailer, toon, arcade, cutout) where they match.
3. Finish with `reference_status.py ... --status cloned --style <id>`; use `partial` with a note if anything could not be rebuilt (for example a font that is not bundled) and say so in your reply. `failed` if the link cannot be opened or has no video. Several links: use the first as the base and add the elements of the others that do not clash, or ask which wins.
4. Read the prompt as the content brief (what to say, who for, the call to action), then continue with the normal plan, draft and render. Notes sent from the page after the final video arrive through `feedback.json` as plain-language changes; apply them and post a new version.

## Professional talking-head standard (always apply)

Every talking-head edit is held to `references/pro-editor-spec.md`: natural cuts that keep the speaker's meaning and meaningful pauses (remove fillers, repeats and retakes, keep the last good take, fade 20 ms at each cut), subtle purposeful camera moves (100 / 105 / 108-110 %), readable captions in safe margins, relevant licensed B-roll with the speaker on screen most of the time, clear voice over ducked music, and every decision kept in an editable list. Never touch the original footage. Before delivering, check speech continuity, repeated phrases, caption sync, face cropping, text overflow and B-roll relevance, and report what was and was not checked. The file also holds the phased roadmap and the Phase 1 audit of this engine; read it before changing the cut, camera, caption, audio or B-roll code, and build one phase at a time.

### Talking-head editing engine (phases 2-10 of the standard)

Use these instead of the older dead-air-only cut when the footage is a talking head. All of them keep the raw upload untouched and write reviewable files.
1. `python <skill>/scripts/analyze_speech.py <folder>` transcribes the RAW footage, finds silences, fillers, false starts, retakes and repeats (last take kept), writes `work/edl.json` (every cut has `kind`, `reason`, `removed`, `enabled`) and `work/transcript_edit.txt`, then renders `work/aroll_full.mp4` with 20 ms fades at every join, a re-timed `work/transcript.json`, and fresh `work/faces.json`. It replaces `prep_reel.py` + `transcribe.py` for talking heads. `--review` stops after the decision list; the interface lists the cuts with switches and posts `action: changes`: run `analyze_speech.py <folder> --apply` to re-cut with the user's choices. Defaults come from `brief.editing` (`fillers`, `retakes`, `silence` seconds or `off`); `music:false` is written to `sound.json` by the server.
2. `python <skill>/scripts/voice_clean.py <folder>` (high-pass, light noise reduction only if the footage is noisy, gentle EQ, 2:1 compression, loudness to -14 LUFS). Run once, after the cut.
3. `python <skill>/scripts/suggest_broll.py <folder>` writes `broll_suggestions.json` (transcript reference, times, visual, category, search terms, important/optional, transition). Keep the speaker on screen most of the time; numbers become cards that need a user-supplied figure, source and date. Choose from the list, fetch with `fetch_broll.py`, then write `scenes.json`.
4. Brief fields read by `build_reel.py`: `camera` (`off|subtle|standard|bold`: 105 / 108-110 / 112-113 %, never two moves within 3 s), `captions` (`off|clean|keyword|bold`: word-synced running captions in three presets; with a preset on, the style's small lead-in lines are dropped; keep scene text minimal so it does not repeat the captions), `graphics` (`lowerThird` uses brand agent/brokerage/handle, `cta` text card in the last seconds; captions stop when the CTA appears).
5. After building, check: re-transcribe the finished `aroll_full.mp4` and compare it with `work/transcript.json` (words missing or extra), look for repeated phrases, look at frames for face cropping and text overflow, and report what was and was not checked.
