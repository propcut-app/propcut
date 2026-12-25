# PropCut technical notes

For people who maintain or extend the plugin.

## Layout

    .claude-plugin/marketplace.json        marketplace entry (version lives here and in plugin.json)
    plugins/propcut/
      .claude-plugin/plugin.json
      commands/propcut.md                /propcut: opens the interface
      hooks/                               first_run.py (opens the page once), auto_update.py (daily background update check)
      skills/realtor-video-maker/
        SKILL.md                           the instructions Claude follows
        references/                        copywriting, graphics, sound, storyboard, styles, talking-head, templates, pro-editor spec
        scripts/                           the pipeline and the local server
        ui/                                the pages (below)

## Interface pages (`ui/`)

| File | Route | What it is |
| --- | --- | --- |
| `home.html` | `/`, `/home` | Landing page: prompt box, quick-start cards, animated "How it works", worldwide section with count-up, Help form, footer |
| `v2b.html` | `/studio`, `/workspace` | The studio: rail, stage, inspector |
| `terms.html` | `/terms` | Terms of use |
| `v2.html` | `/v2` | Previous single-column interface |
| `index.html` | `/classic` | Original interface (not linked) |

Pages are read from disk on every request, so editing HTML needs no server restart. Editing `intake_server.py` does.

Design notes for the pages:

- Light and dark mode through `html[data-theme]` and `localStorage["propcut-theme"]`; a script in `<head>` applies it before paint.
- A prompt typed on the home page is stored in `sessionStorage` (`propcut_prompt`, `propcut_step`) and prefilled in the studio only when its prompt is empty.
- Motion on the home page uses only `transform`, `opacity`, `filter` and `clip-path`; wheel smoothing is time-based and desktop-pointer only; everything is off under `prefers-reduced-motion`.
- The "How it works" walkthrough is a pure function of time (`seek(t)`), so it can be scrubbed.

## Local server (`scripts/intake_server.py`)

Python 3 standard library only, bound to `127.0.0.1`.

    python intake_server.py --project <folder> [--port N] [--open]

Main routes: `POST /brief`, `/storyboard`, `/feedback`, `/edl`, `/edits`, `/references`, `/rebuild`, `/help`; uploads under `/upload/<kind>` and `/upload/attach/<name>`; reads of `/state`, `/storyboard`, `/styles.json`, `/result`, `/output/<file>.mp4` (Range), `/build/<file>`, `/broll`.

`POST /feedback` writes `feedback.json`: `{action: changes|final|render, note, attachments[], links[], stamp}`. Claude waits for it with `wait_for.py <project> feedback`.

## Pipeline

All scripts take the project folder as the first argument.

    prep_reel.py        probe, 90 s raw cap, work files
    analyze_speech.py   transcript, silences, fillers, false starts, retakes (last take kept), decision list
    voice_clean.py      EQ, light compression, loudness
    suggest_broll.py    B-roll ideas from the words
    (Claude writes scenes.json from the brief)
    make_storyboard.py  scene-by-scene storyboard
    build_reel.py       --draft builds the editable draft; no flag renders the final video
    mix_audio.py        synthesized sound design and mix
    post_result.py      publishes the draft or result to the interface (draft also runs scene_snaps.py)
    progress.py         the progress line shown in the studio
    wait_for.py         blocks until brief | storyboard | feedback arrives

The final MP4 is rendered only after `feedback.action == "render"`.

Styles live in `ui/styles.json` and `scripts/` (`style_pack.py`, `bp_background.py`, `searchlight.py`, `style_art.py`, `build_zoomwave.py`, and more). `reference_status.py` records what was cloned from each reference link.

## Data on disk

| Where | What |
| --- | --- |
| `~/PropCut-Video/<project>/` | uploads, work files, `brief.json`, `scenes.json`, `feedback.json`, drafts, output |
| `~/.propcut/profile.json` | brand colors, fonts, sound settings (survives updates) |
| `~/.propcut/update.log` | auto-update log |
| `~/PropCut-Video/help/` | `help_messages.jsonl`, `smtp.json` (never committed) |

## Releasing

See [PUBLISHING.md](../PUBLISHING.md). Raise the version in both `plugin.json` and `marketplace.json`, add a line to `CHANGELOG.md`, commit and push to `main`. Installed copies with auto-update pick it up the next time Claude Code starts.

Never commit `smtp.json`, app passwords, tokens, or customer footage.
