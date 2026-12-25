# Sound: music bed and sound effects

Goal: every cut, pop-up and animation gets a matching sound, and the realtor can change loudness, swap sounds or mute single moments without a re-edit. Everything is generated locally, so there is no licence to track and nothing is downloaded.

## Pipeline

1. The builder (`build_full.py`) writes `<project>/sfx_events.json`: one entry per moment, `{"t": seconds, "cat": category}`.
2. `scripts/make_sound_assets.py <project>/assets` synthesizes the library on first use (about 5 s): `assets/sfx/*.wav` plus three music beds `assets/music/{upbeat,luxury,cinematic}.wav`. `sfx/manifest.json` stores each effect's `peak` time (the loudest instant) so the mixer lands that instant on the event, not the start of the file.
3. `scripts/mix_audio.py <project>` reads `sound.json` (falls back to `scripts/sound.default.json`), ducks the music under the voice, places the effects, caps the peak at -6 dB and writes `assets/bed.wav`.
4. The composition plays `bed.wav` as `<audio id="bed">`; the A-roll `<video>` keeps the original voice. Rebuild the HTML after the first mix so the audio element is included (`build_full.py` adds it when `assets/bed.wav` exists).

Mixing is seconds long and needs no visual render. To let the realtor hear a change before the final render, mux the last approved picture with the new bed:

```
ffmpeg -y -i approved.mp4 -i <project>/assets/bed.wav -filter_complex "[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k preview_with_sound.mp4
```

(Use only when the approved file has no bed yet; otherwise mux against the voice-only source.)

## Categories (what triggers them)

| category | moment | default sound |
| --- | --- | --- |
| transition | every A-roll <-> B-roll/card cut (the white flash) | whoosh |
| word | a headline word lands (hook or front) | hit |
| connector | small connector text and serif accent lines | tick |
| caption | a lime caption pill pops in | pop |
| zoom | punch-in / zoom-out / pulse on the A-roll | whoosh_soft |
| card | a neon card opens | shimmer |
| cta | end card | riser |

Effects available: whoosh, whoosh_soft, swoosh, swipe, hit (soft sub-boom), pop (bubble pop), tick, shimmer, ding, riser. They are synthesized with resonant band-pass sweeps and a small room tail, not bare noise, to avoid a cheap synthetic sound; for a studio-grade library the realtor can drop licensed WAVs into `assets/sfx/` using the same names (and add the peak time to `manifest.json`). Moods: upbeat (Zoomwave), luxury (Clean typo), cinematic (serious market/finance topics).

## What the realtor can adjust (`sound.json`)

- `music.enabled`, `music.mood`, `music.volume` (relative to speech: 1.0 = 8 dB under the voice, default 0.3 = about 18 dB under), `music.start` (skip into the track), `music.file` (their own track; they are responsible for the rights), fades.
- `music.duck.amount` (0.6 = music drops 60% while someone speaks), `threshold`, `attack`, `release`.
- `sfx.enabled`, `sfx.master`, and per category `enabled`, `volume`, `sound`.
- `overrides["<category>@<seconds>"]` for one moment: `mute`, `sound`, `volume`, `offset` (negative = earlier). Keys must match `sfx_events.json` exactly.

Map plain requests to edits: "too busy" -> lower `sfx.master` or disable `zoom` and `connector`; "I can't hear the music" -> raise `music.volume` in steps of 0.03; "music fights my voice" -> raise `duck.amount`; "that whoosh at 17 s is loud" -> override `transition@17.3` with a lower volume. Re-run `mix_audio.py`, then confirm by numbers (below) and let them listen to the preview.

## Level rules (why effects never beat the voice)

The mixer measures the realtor's speech level and sets everything relative to it. Every effect is normalized to speech level, then lowered by `sfx.below_voice_db` (default 6 dB) and by its category volume. After placing all effects it checks the loudest 400 ms and trims them if they come within 3 dB of speech. `mix_audio.py` prints `levels: voice | music | effects` in dB relative to the voice; confirm music about -18 and effects about -12 or lower.

## Checks before delivery

- Mixed peak must stay below -1 dBFS and not exceed the original voice peak; speech must stay the loudest element (use the printed levels).
- Never trust the files by eye: confirm `sfx_events.json` times match the visual cuts after any timing edit, and rebuild before mixing.
- Procedural music is simple. Say so honestly, and offer `music.file` for a licensed track when the realtor wants a more produced sound.
