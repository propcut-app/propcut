#!/usr/bin/env python3
"""Ask the realtor a yes/no question as a popup on the PropCut page (instead of a question in the terminal).

Usage: ask_user.py <project_dir> --title "Install extra packages?" --text "scipy and OpenCV from pypi.org, about 100 MB, once." [--yes "Install"] [--no "Not now"] [--id ID]
Writes <project_dir>/ask.json (the page shows it within a few seconds) and removes any old answer.json.
Then run `wait_for.py <project_dir> answer` in the background: it exits with the choice (yes or no) when the realtor clicks a button.
Only ask about things that need their say (downloads, installs). Keep the text to two plain sentences: what, how big, from where.
"""
import argparse, json, pathlib, time, uuid

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--title", required=True); ap.add_argument("--text", required=True)
ap.add_argument("--yes", default="Yes"); ap.add_argument("--no", default="Not now"); ap.add_argument("--id", default=""); a = ap.parse_args()
P = pathlib.Path(a.project); P.mkdir(parents=True, exist_ok=True)
qid = a.id or uuid.uuid4().hex[:10]
(P / "answer.json").unlink(missing_ok=True)
(P / "ask.json").write_text(json.dumps({"id": qid, "title": a.title[:120], "text": a.text[:600], "yes": a.yes[:30], "no": a.no[:30], "stamp": time.time()}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"asked ({qid}); now run: wait_for.py {a.project} answer")
