# Professional talking-head editor: standard and roadmap

Standing brief from the product owner. Every talking-head edit made with this skill is held to it. The goal: a video that feels cut by an experienced social-media editor, never a slideshow or a random AI edit, while keeping the speaker's natural delivery and exact meaning.

**Working rules**
- Inspect the project first and keep everything that works. Do not rebuild what exists.
- Build in the phases below, one at a time. After each phase report: what changed, what was tested, what is still open.
- Never change the original footage. Every decision lives in an editable list (`deadair.json`, `scenes.json`/`storyboard.json`, `edits.json`) so the user can review, switch off or adjust it.
- The user controls every major AI decision (cuts, fillers, silence sensitivity, captions, camera motion, B-roll, music).

**Content and output.** Real-estate talking heads: education, market updates, buyer/seller advice, property marketing, personal brand. Output for Reels, TikTok, Shorts: 1080x1920, 9:16, 30 fps, MP4 H.264, AAC.

## 1. Analysis
Transcript with word timestamps, sentence boundaries, silences, filler words, repeated phrases, mistakes and retakes, speaker info, important statements, natural pauses, audio quality. Produce an editable transcript and a proposed edit decision list. Never remove meaningful pauses or alter the intended meaning.

## 2. Smart cuts
Silence and filler detection, repeated-sentence and mistake detection (keep the last good take), smart jump cuts, natural pauses kept, short audio crossfades at every cut. Do not cut every pause; avoid unnatural pacing; never cut inside a word or syllable; keep sentences continuous.

## 3. Camera
Original 100%, subtle 105%, emphasis 108-110%, then return to original. Face-aware reframing and dynamic vertical crop. Punch-ins only on meaningful statements, emphasis points or scene changes, with smooth easing and consistent framing. No head cropping, no edge artifacts.

## 4. Captions: three presets
A Clean Minimal, B Dynamic Keyword Highlight, C Bold Creator. Word-level sync, accurate timestamps, keyword highlight, sentence-aware grouping, consistent position inside safe margins, short entrance and exit. No excessive bounce.

## 5. B-roll director
For each opportunity: transcript reference, start/end, visual description, asset category, suggested duration, transition, important or optional. Use original, licensed, user-provided or AI-generated visuals only. Never invent market statistics or visual evidence. Keep the speaker on screen for most of the video unless the user picks another style.

## 6. Audio
Noise reduction, voice normalisation, loudness management (about -14 LUFS for social), EQ and compression only where needed, fades, background music with automatic ducking. Speech stays clear and dominant; do not over-process the voice.

## 7. Motion graphics
Animated title, lower third, keyword emphasis, number highlights, statistic graphics, CTA, subtle transitions. Smooth and consistent, no excess effects.

## 8. Editing director
One structured decision list covering: which silences go, which pauses stay, where punch-ins go, where B-roll shows, which words are highlighted, when graphics appear, how pacing is kept.

## 9. Rendering
Deterministic frame-based rendering for captions, titles, camera, graphics, transitions; FFmpeg for cutting, audio processing and final encode. Evaluate Remotion against the current HTML-frame renderer before adopting it. Preserve the source.

## 10. Interface
Upload; transcript view; review proposed cuts; filler removal on/off; silence sensitivity; caption preset; camera-motion intensity; B-roll suggestions; music choice; preview; render.

## 11. Quality control
Check speech continuity, missing words, abrupt cuts, audio glitches, caption sync, face cropping, camera motion, B-roll relevance, text overflow, render errors. Make at least three sample edits in different speaking styles and compare them with the previous implementation.

## Phases
1 Audit the current engine (below). 2 Transcription and silence analysis. 3 Smart cut engine. 4 Camera framing and punch-ins. 5 Caption engine. 6 B-roll intelligence. 7 Audio processing. 8 Graphics and transitions. 9 Interface. 10 Test and render samples. Do not start a phase before the previous one is reported.

---

## Phase 1 audit: current engine against this standard

| Area | What exists now | Gap |
|---|---|---|
| Analysis | `transcribe.py` word timestamps; `prep_reel.py` face boxes every 0.25 s; dead-air scan | No filler, repeat, retake or audio-quality detection in code. Repeats were found by hand (n-gram check) in the last test. No sentence-level editable transcript view. |
| Cuts | `prep_reel.py` cuts pauses over 0.4 s down to a short gap (`deadair.json`); `--keep-pauses` switch | All-or-nothing, no sensitivity setting, no per-cut review, no filler removal, no retake removal, no crossfade control (a manual 20 ms fade was added by hand). |
| Camera | Zoom per scene: none / in / out / pulse; face boxes keep text off the face; Edit tab keyframes | No 105/108-110 % levels, no meaningful-statement targeting, no intensity setting; zoom is chosen per scene by the planner. |
| Captions | Style-driven key words and connectors; `caption` role exists | No three word-synced presets with full-sentence captions; the styles show key words, not running captions. |
| B-roll | `fetch_broll.py` (Pexels, Pixabay, Mixkit, Coverr) plus storyboard media | No suggestion list with importance, transition or asset category; relevance is checked only by eye. |
| Audio | `mix_audio.py` music bed with ducking and sound effects, level report | No noise reduction, EQ, compression or loudness normalisation of the voice. |
| Graphics | Cards (stat, etc.), per-style animations, icons | No lower thirds or CTA presets as separate controls. |
| Decision list | `deadair.json`, `scenes.json`, `storyboard.json`, `edits.json`; originals kept in `uploads/` | Decisions are spread over several files; no single reviewable EDL. |
| Rendering | Browser frame-seek render of the HTML composition, 1080x1920, 30 fps; FFmpeg for assets | Remotion not evaluated; render pipeline not benchmarked against this spec. |
| Interface | Classic (Brief, Scenes, Edit, Preview) and v2 (prompt + links) | No cut review, silence slider, filler toggle, caption presets, motion intensity or B-roll suggestion panel. |

Recommended first build step: Phase 2 and 3 together as `analyze_speech.py` (fillers, repeats, retakes, silences with a sensitivity value, writing one `edl.json`) feeding `prep_reel.py`.


---

## Status after phases 2-10 (tested on three samples: playful realtor, calm finance explainer, finance short)

| Phase | Built | Tested | Still open |
|---|---|---|---|
| 2 Analysis | `analyze_speech.py`: raw transcript, silences, fillers, false starts, retakes, repeats, restart phrases, audio quality (SNR, level), `edl.json`, `transcript_edit.txt` | Both retakes in the Santa footage and its false start found automatically; calmer footage got only 4-5 cuts | Whisper often drops fillers, so "um/uh" are rarely found; no speaker count; "important statements" are not scored |
| 3 Smart cuts | Cuts sit in word gaps, sentence pauses keep 0.35 s, mid-sentence 0.14 s, 20 ms fades, per-cut on/off, sensitivity | Re-transcribing the output matched the expected words 98.8 %; no overlaps or gaps over 0.42 s; no repeated 4-grams left | Not every mistake type (mumbling, restarts without a marker) is detected |
| 4 Camera | `brief.camera` off/subtle/standard/bold (105, 108-110, 112 %), moves spaced 3 s apart, return to 100 % | Draft zooms read back as 8-10 % | Moves still follow the scene plan, not an automatic emphasis score; face-aware crop is only the existing text-avoidance |
| 5 Captions | `brief.captions` clean / keyword / bold, word-synced, sentence-aware groups, safe margins | Real render checked for bold; clean and keyword checked in the browser | Keyword choice is rule-based (long non-stop words, numbers) |
| 6 B-roll | `suggest_broll.py` list with importance, category, search terms, transition, share cap | Run on the Santa footage (8 sensible suggestions, 29 %) | Relevance still needs a human look; stock clips are chosen from thumbnails |
| 7 Audio | `voice_clean.py`: high-pass, optional denoise, EQ, 2:1 compression, loudness | -23.0 to -14/-16 LUFS measured; peak -1.5 dB; no clipping from the process | Noise reduction branch not exercised (all samples were clean); rendered mix measured -16.0 LUFS before the default target moved to -14 |
| 8 Graphics | Lower third, CTA card, captions yield to the CTA | Both seen in the browser | Number/statistic cards and transitions are the older style-specific ones |
| 9 Interface | v2: "Editing controls", cut review with switches, B-roll list, Apply | `/edl` read and toggle tested through the page; the cut list renders | Transcript editing is read-only; the classic interface has no new controls |
| 10 Samples | Three projects rendered or built; one full MP4 render | 1080x1920, 30 fps, H.264, AAC, 43.6 s | Only one sample fully rendered; no comparison clip of the old engine |
