# Storyboard: the scene-by-scene plan

The realtor approves a plan, not a render. Write one scene per beat of the story, 1.5-5 s each, covering the whole video with no gaps (`start` of a scene = `end` of the previous one).

## scenes.json (input to `scripts/make_storyboard.py`)

| field | meaning |
| --- | --- |
| `start`, `end` | seconds in the final video |
| `kind` | `aroll` (speaker + type), `broll_full` (full-screen B-roll, no A-roll on top), `broll_split` (square B-roll top, A-roll bottom 50/50), `card_split`, `card_full` (neon cards), `cta` (end card) |
| `label` | 2-3 word title shown in the timeline |
| `speech` | exact transcript words spoken in the scene; empty if none |
| `onscreen` | list of `{text, role}`; roles `hook` (behind the speaker), `keyword` (front, below the chin), `connector`, `caption` (pill), `cta` |
| `media` | `{source: aroll\|stock\|photo\|card\|image, name, note, file, spec, motion, fit}`; `photo` uses a file from the brief's photos, `stock` needs `file`, `card` takes a `spec` (stat, list, compare, quote, cta), `image` needs `file` (see `graphics.md`) |
| `zoom` | `none`, `in`, `out`, `pulse` (A-roll emphasis) |
| `why` | one short line explaining the choice, in the realtor's language |
| `thumb_from`, `thumb_at` | optional: take the thumbnail from another file/time (e.g. a B-roll clip or photo) |

Rules that keep the plan buildable: hook (first ~3 s) and CTA stay on A-roll or the end card; at most 2-3 neon cards per 40 s; every number on screen must come from the speech, the prompt or the listing; every zoom ends at scale 1.0 before any front word appears; stock B-roll is listed as `stock` with a `name` and is downloaded straight from free sources by `fetch_broll.py` when the realtor asked for B-roll (see SKILL.md, B-roll downloads).

## storyboard.json (what the interface reads and writes)

Claude writes `state: "draft"` with a `revision`. The interface lets the realtor edit `onscreen[].text`, `kind`, `media`, `zoom`, `sfx.mute`, `note`, `removed` per scene and writes back `state: "revised"` (or `"approved"`) with a new `user_stamp`. `wait_for.py <folder> storyboard` exits on that change.

## Applying a revision

1. Diff each scene against what you last posted (the file keeps the realtor's edited values in place).
2. Apply structural edits first (`kind`, `media`, `removed`: removing a scene extends the neighbouring A-roll), then text, zoom and sound; then interpret each free-text `note` (it may touch several fields, or neighbouring scenes).
3. Keep the realtor's edited text verbatim unless it would cover the face or break a font-size floor; if so, say what you changed and why in that scene's `why`.
4. Re-check the build constraints (face-safe zones, timing, sound events), post `make_storyboard.py ... --revision N+1 --state draft` with fresh thumbnails, restart the watcher, and tell the realtor in one line what changed.
5. On `approved`: build the editable DRAFT (`build_reel.py <folder> --draft`) and post it with `post_result.py <folder> draft`; the realtor adjusts text, photos, zooms and color in the Edit tab and only then asks for the render (SKILL.md step E). No second preview is needed unless something had to deviate from the approved plan.


## What the builder does with it

`build_reel.py` turns every scene into the layout its `kind` names, applies `zoom`, drops sound effects for scenes with `sfx.mute`, and shows a `removed` scene as the plain speaker (the speech keeps playing, so the timeline never shifts). Keywords on a picture scene become caption pills; keywords on a speaker scene become face-safe type. A word that cannot fit without covering the face is skipped and reported, never forced.
