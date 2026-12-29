# Changelog

## 0.10.0
- Removed: the demo mode, the "PropCut demo" watermark and the license-key unlock that an earlier build of this release had added. PropCut makes and lets you download finished videos with no key and no watermark.
- Changed: videos are now made through a small `propcut-engine` skill. It hands the finished-video step to the style engine installed next to PropCut, so the engine can be updated without changing PropCut.
- Changed: wording across the page, the guides and the skill says "short video" instead of "reel".

## 0.9.0
- New: your own library. Every reference link you attach is saved on your computer (`~/.propcut/library.json`, never inside a project or the plugin), together with the style it was matched to, its accent colour and what could not be copied. The studio shows it under the link box as "Your library" with Use and Remove buttons, and Claude reuses a saved match instead of studying the same link twice. Styles save themselves, with no save button: the look made from each reference when a video is delivered, and every style you make with the Lemo-Opuscar skill, are added to the library automatically.
- Fixed: the Scenes tab was empty for videos made with the Lemo-Opuscar engine (they have no editable draft). It now shows one frame per scene taken from the finished video.

## 0.8.0
- Every video is now made with the Lemo-Opuscar library: the style list is its 99 styles (ids `lemo:<folder>`), and the skill sends video making to the `lemo-opuscar` skill instead of PropCut's own styles. The 40 earlier PropCut styles are gone from the style list. The page hint now says Claude picks one of 99 styles.

## 0.7.2
- Create my video could stay greyed out after a brief that Claude had not picked up yet (for example one sent before Claude Code was connected). The page now treats such a brief as not sent, and choosing a new video always unlocks the button again.

## 0.7.1
- The Create my video button moved from the top bar to the left step list, directly under Brand and editing, with its hint underneath. Render final video stays in the top bar.

## 0.7.0
- Automatic video compression: whatever the size of the uploaded video (a 4K phone clip, a camera file of many GB), PropCut shrinks it to 1080p (short side) H.264 right after the upload, keeps the same file name, and never upscales or replaces a file with a bigger one. Videos that are already 1080p or smaller and light are left alone. The page shows the progress and the before/after size, and Create my video waits until it is done. Original is kept if anything fails. New script `compress_video.py`, new `GET /compress`.

## 0.6.3
- The "Claude Code is not connected" notice no longer floats over the page. It is now a small chip in the top bar next to the theme button; the explanation opens only when you click it, and "Hide for now" removes it for the session.

## 0.6.2
- The "Claude Code is not connected" notice is now a small dark pill in the top-right corner: one line, a Details button for the longer explanation and any missing tools, and a close button that hides it for the session. It disappears by itself once Claude Code connects.

## 0.6.1
- Studio: the audio player in the right-hand panel no longer runs past the panel edge (the time label was cut off), and the phone preview now always fits its column in tall, narrow windows.

## 0.6.0
- New name, logo and look: the product is now PropCut. New wordmark (light and dark), app icon and favicon, and every page, launcher, command (`/propcut`), folder (`~/PropCut-Video`) and setting uses the new name.
- The friendly browser address is now `propcut.localhost`.
- Installs made before this version cannot update themselves to it, because the name, folder and repository address changed. They need the new zip once; after that updates work as before.

## 0.5.5
- New live activity feed under the progress checklist: every step of the work in plain words (listening to the video, preparing footage, writing the storyboard, building the draft, mixing sound, downloading a clip, and your own actions such as approving the plan). `scripts/activity.py` writes it, the build scripts add to it by themselves, and the page shows it through `GET /activity`.
- The browser now opens PropCut at `http://propcut.localhost:<port>` instead of `127.0.0.1`, so the address bar says propcut. Browsers send any `*.localhost` name to this computer by themselves; nothing is installed or changed on the system. `127.0.0.1` keeps working.

## 0.5.4
- The product is now called PropCut everywhere: plugin `propcut` (marketplace `propcut-market`, command `/propcut`), launchers `open_propcut.bat` / `.command`, environment variables `PROPCUT_*`, settings in `~/.propcut`, video projects in `~/PropCut-Video`. Copies installed before this version keep working but cannot update across the rename: install the new zip once.
- New `scripts/install_deps.py` installs the missing Python packages (scipy, OpenCV, ...) once, from PyPI only, so nothing is downloaded in the middle of the first video; `check_setup.py` points to it.
- Questions for the realtor now appear as a popup on the PropCut page: `scripts/ask_user.py` opens one, the realtor's click is read with `wait_for.py <folder> answer`. The page also offers an **Install** popup by itself when Python packages are missing and runs `install_deps.py` on click.
- The skill no longer asks about stock B-roll clips, which were always covered by the standing permission.

## 0.5.3
- The product now updates from its new home, `propcut-app/propcut`. Copies built from 0.5.2 keep working but get no further updates; install the 0.5.3 zip once.

## 0.5.2
- Zip installs now update themselves. When the interface starts (at most every 6 hours) it reads the newest version from this repository and, if newer, downloads it over HTTPS and replaces only the program files (scripts, interface, references, tests). Old files go to `.backup/`, a failed update is rolled back, launcher files and `smtp.json` are never touched, and nothing about the user is sent. Only runs when `zip-install.flag` is in the folder; off with `PROPCUT_NO_UPDATE=1`. New `VERSION` file, `scripts/self_update.py`, `GET /update`, a notice in the interface after an update.
- Signed releases. Every release carries `MANIFEST.json` (SHA-256 of every program file) and `MANIFEST.sig` (the owner's Ed25519 signature, checked with the public key built into `scripts/integrity.py`). When the interface starts, every install (zip and plugin) checks its files against the signed list; a changed, deleted or added program file is put back from the repository (extra files are moved to `.backup/`), and if that is not possible the interface does not start. Updates and restores refuse any archive whose signature, file hashes or paths do not check out, so a compromised GitHub account alone cannot ship code to customers.
- New owner tool `tools/release.py` signs a release; `.gitattributes` keeps line endings byte-exact.

## 0.5.1
- The Studio page now says when Claude Code is not connected ("Open Claude Code and say: open PropCut") instead of waiting silently on "Got your brief". It hides by itself once Claude Code listens (`wait_for.py` heartbeat, `GET /agent`).
- New setup check, `scripts/check_setup.py` and `GET /setup`: lists what the computer still needs (Claude Code, Python, ffmpeg, Node.js, Python packages) with the install command for each.
- Fix: the Windows launcher built the project folder from `%DATE%`, which only works with US-style dates; the date now comes from Python, so any regional setting works.
- Fix: file uploads (PUT) now get the same Host and Origin check as every other request, with tests.
- Wording: footage stays on the computer, but the pages load fonts and an animation library from the internet.

## 0.5.0
- New workspace-style studio (rail, stage, inspector) at `/studio`, with a scene-by-scene preview, a prompt box per scene, and attachments (photo, PNG, GIF, SVG, video, audio, article, link) on any prompt.
- New home page at `/`: prompt box, quick-start cards, an animated "How it works" walkthrough, a "1,000+ agents worldwide" counting section, a Help form and a thin footer. Light and dark mode on every page.
- Smooth, time-based scrolling, scroll-reveal choreography and scroll-linked depth; all of it off under reduced motion.
- Terms page at `/terms`.
- Help form posts to the local server (`/help`): messages are saved to `~/PropCut-Video/help/help_messages.jsonl` and emailed over SMTP when `smtp.json` exists. See `docs/HELP-FORM.md`.
- Minimal progress line while Claude works; PropCut branding; Pinterest-reference styles; Searchlight style; `reference_status.py`.
- Documentation: `docs/USER-GUIDE.md`, `docs/TECHNICAL.md`, `docs/HELP-FORM.md`.

## 0.4.0
- Version 2 interface: prompt plus reference links to clone, "Editing controls", cut review with on/off switches, B-roll ideas panel.
- Talking-head engine: `analyze_speech.py` (silences, fillers, false starts, retakes; last take kept; reviewable decision list), `voice_clean.py` (EQ, light compression, loudness), `suggest_broll.py`, camera intensity levels, three word-synced caption presets, lower third and CTA card.
- Pink Pop style cloned from a reference reel; Behind the Person styles shifted down so text stays readable.
- Icon tiles can use icons Claude draws for the video's own topics (add `icons: [{name, svg}]` to a scene in the plan; 24x24 shapes only); tiles no longer cover cards or B-roll.
- Icon tiles (Neon Pulse, Studio Cut) now show icons that match what you are saying at that moment (money, card, bank, home, key, chart, phone, shield, clock and more).
- Every style now has its own text animation (slide-and-skew flicker, mask wipe, elastic pop, blur-rise, letter-spacing reveal, 3D turn, drop-in) and its own alignment; the Neon Pulse swoosh sits below the text instead of over it.
- Studio Cut rebuilt from its reference: gold keywords with italic serif lead-ins, small white captions, and paper cards with a faded chapter number, coloured bars and orange icon tiles.
- Neon Pulse rebuilt from its reference: neon-lime keywords with white lead-ins and a stack of green glass app tiles beside the speaker at chapter changes.
- Violet Pop rebuilt from its reference: purple studio light, key-word pills, thin labels, glass number orbs on the chest and cards with outlined numbers.
- Cyan Tour: keywords rotate in real 3D (stacked depth layers with perspective) and rounded photo tiles from your B-roll float beside the speaker, never over the face.
- Cyan Tour rebuilt from its reference: 3D-glow cyan words, small white labels, B-roll that arrives out of a motion blur, brand watermark top-left and handle bottom-left, and a white flash at the end.
- Noir Doc rebuilt from its reference: small white captions, wide-tracked titles, black-and-white emphasis scenes ("look": "mono"), full-bleed B-roll above you in split scenes and a soft white fog between scenes.
- Four more cloned styles: Violet Pop (glass number orbs, lavender glow), Podcast Gold, Noir Doc (near-monochrome documentary), Cyan Tour (cyan glow text with count-ups and whip cuts).
- Text in the phone preview and the Scenes thumbnails is large and wraps to fit, so nothing is cut off.
- Podcast Gold rebuilt from its reference: serif captions on every few words, editorial serif phrases in normal capitalisation, and B-roll in a rounded frame on a cream card.
- Fixed two on-screen words overlapping when the last word of a scene is close to the scene end.
- New editing style: Studio Cut (light-leak open, bloom transitions into paper cards, zoom punch on every cut back, moody warm grade).
- New editing style: Neon Pulse (neon swoosh on every scene, warm flash cuts, chapter counter, teal-dark grade).
- Brief tab: the phone preview and the style cards now look different for every editing style.
- The phone preview text (hook, key figure, lead-in, label) is read from what you say in the uploaded video; once Claude plans the scenes it uses the plan's own hook text.
- Face-safe crop: the bottom-half speaker in split scenes is positioned from the face map, so the head is never cut; overlapping labels in card thumbnails fixed.
- Stock B-roll is downloaded automatically (also when you pick it in Scenes); the scene thumbnail shows the real clip.
- The phone preview in Brief uses a frame of your own video; scene thumbnails show the planned hook text, key words, B-roll and cards.
- Text can now use Opacity, Size, Width, Height, Move and keyframes like pictures do. Lightsweep runs once.
- Text colour, Glow / Deep glow / None, ten drag-and-drop text effects (adjustable start and length inside the text) and a + Add text button.
- Headlines wider than the picture wrap onto more lines instead of running off the screen.
- Typing a space in the text box starts a new line automatically.
- Text: rotate, letter space, line space, ABC/abc/Abc and Enter for new lines. Zoom blocks show start and end keyframes and an Ease choice.
- Edit tab: the Render bar is now at the top, the timeline is taller and fits one screen with the other panels, and finishing goes Edit, then Preview, then Render.
- Dead air (pauses over 0.4 s) is cut out of the raw video automatically.
- Progress checklist while Claude works (which step, a note, last update), so nobody waits without knowing where things stand.
- Raw video is capped at the first 90 s so the plan is ready in about 3 minutes; faster face finding, new transcribe.py; sound mixing 360x faster (6 min to 2 s on a 90 s video).
- Bigger preview in the middle, fewer buttons, and the Render bar sits under the timeline instead of over it.
- Video row: every cut now plays its own part of the original recording. Drag an edge to trim it (it can grow back into the original footage), drag the middle to move it before or after another cut, Split cuts one in two, Delete cut removes one. The draft rebuilds by itself and the sound is remixed in the background.
- New Fonts card: pick any font installed on the computer (copied into the project for the render).
- Editor colours now match the rest of the site (white cards, black and lime) instead of a black block; more space between the timeline and the Render bar.

## 0.3.1
- Edit workspace fits one screen: the preview and the timeline are always visible together, with no page scrolling.

## 0.3.0
- The Edit tab is now a workspace like a video editor: your panels on the left, controls in the middle, preview on the right, light and color at the far right, timeline underneath.

## 0.2.1
- Automatic updates: a quiet daily check at Claude Code start. Realtors no longer need to turn on auto-update.

## 0.2.0
- New Edit tab: a live draft you can edit before the final render (move and resize text, photos, cards and the camera layer; light and color look).
- Ask Claude in words from the Edit tab, or edit by hand.
- Fix any sentence on screen. Full transcript captions: draggable, three positions, three color styles, size.
- CapCut-style timeline: Video, Media, Words, Captions, Zoom, Music and Sound rows; move, resize, snap, split.
- Drag PNG, JPG, GIF, MOV, MP4 and MP3 files from your computer straight onto the timeline.
- Shapes (box, triangle, circle, oval) with rounded corners.
- Keyframes for opacity, size, width, height and position.
- Zoom in, zoom out and pulse blocks you drag onto the timeline.

## 0.1.0
- First release: upload, brief, storyboard, preview, per-scene revision.
