# Talking-head reel (reference style)

The target look, taken from a luxury-agent Short: a vertical clip of the agent speaking to camera, edited so it feels designed but stays fast to make.

## Anatomy of the style
1. **Subject first.** The agent fills the center of a 9:16 frame, cropped so the head sits around 35-45% from the top. Never shrink the speaker to make room for graphics.
2. **Word-synced captions.** Small caption box (2 short lines, white on dark translucent, rounded) near the top third, but below the top 10%. Words highlight as spoken. Source: a word-level transcript (Whisper via `video-edit`/`media-use`), never hand-timed.
3. **Keyword hits.** One or two key words per sentence (e.g. "$1M", "the number", "PROPERTY") appear as large display type, accent color gradient or gold, sitting BEHIND the speaker so the person overlaps the text. This needs a person cutout (`media-use` cutouts) and a layer order of video, then text, then cutout. Fall back to text in front if the cutout is poor.
4. **Brand bug.** Logo watermark top-right, small, constant. Safe-zone aware (see SKILL.md).
5. **Dead-air removal.** Cut pauses, false starts, and repeated takes by the transcript; keep the last good take. Add a 3-6% slow push-in on long holds so the frame never freezes.
6. **Light b-roll inserts** (optional): 1.5-2 s property shots over lines that name a place or feature, picture-only so the speaker's voice continues.
7. **End card.** 2-3 s with name, contact, and one CTA line.

## Inputs
Required: the talking-head video file. Strongly preferred: logo (PNG), brand colors, script or topic. Optional: b-roll photos/clips.

## Rules
- Quote the transcript exactly in captions; fix only obvious transcription errors, and ask if a number is unclear (prices must match what the agent meant).
- Keyword graphics only for words that matter: numbers, prices, places, one emotional word. Max 1 per ~3 seconds.
- Do not invent claims the agent did not say. Highlighting is emphasis, not new content.
- Tell the realtor when you removed content, and offer the uncut version.
