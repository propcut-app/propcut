#!/usr/bin/env python3
"""Tell the interface which step the work is on, so the realtor is never left waiting without knowing where things stand.

Usage: progress.py <project_dir> <step> [--note "what is happening right now, plain words"] [--pct 0-100]
Steps, in order: received, reading, planning, review, building, draft, rendering, ready
  reading   = watching the video: speech to text, finding the face
  planning  = choosing scenes and writing the storyboard
  building  = building the editable draft (after the realtor approved the plan)
  rendering = rendering the final video
The interface shows a checklist with a note and a progress bar. Call it at real milestones (and every minute or so during a long step,
with a fresh --note or --pct) so the "last update" line stays honest. Steps the files already prove (storyboard posted, draft built) are
also detected by the server, so a missed call never shows a wrong step.
"""
import argparse, json, pathlib, time

STEPS = ["received", "reading", "planning", "review", "building", "draft", "rendering", "ready"]
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("step", choices=STEPS); ap.add_argument("--note", default=""); ap.add_argument("--pct", type=float)
a = ap.parse_args(); f = pathlib.Path(a.project) / "progress.json"
old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
now = time.time(); same = old.get("step") == a.step
doc = {"step": a.step, "note": a.note, "pct": a.pct, "step_started": old.get("step_started", now) if same else now, "updated": now}
f.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8"); print("progress:", a.step, a.note)
import activity; activity.log(a.project, a.note, a.step)
