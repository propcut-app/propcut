#!/usr/bin/env python3
"""Block until the realtor does something in the interface, then exit (so a background run wakes Claude).

Usage: wait_for.py <project_dir> brief                 exits when brief.json is saved with a new 'submitted_at'
       wait_for.py <project_dir> feedback              exits when the realtor presses Render final in the Edit tab, or sends notes / marks final in the Preview tab
       wait_for.py <project_dir> answer                exits when the realtor clicks a button in the popup that ask_user.py opened (prints yes or no)
       wait_for.py <project_dir> storyboard            exits when the realtor sends revisions or approves (state: revised | approved)
Prints one line saying what happened. Poll interval 2 s, gives up after --timeout seconds (default 6 h).
Run it with the shell's background option; the harness notifies when it exits.
"""
import argparse, json, pathlib, sys, time

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("what", choices=["brief", "storyboard", "feedback", "answer"])
ap.add_argument("--timeout", type=int, default=6 * 3600); a = ap.parse_args()
P = pathlib.Path(a.project)


def read(name):
    try: return json.loads((P / name).read_text(encoding="utf-8"))
    except Exception: return None


if a.what == "brief":
    base = (read("brief.json") or {}).get("submitted_at")
    check = lambda: (read("brief.json") or {}).get("submitted_at") not in (None, base)
    msg = "brief submitted: read brief.json and plan the scenes (write storyboard.json with make_storyboard.py)"
elif a.what == "answer":
    qid = (read("ask.json") or {}).get("id")
    check = lambda: bool(qid) and (read("answer.json") or {}).get("id") == qid
    msg = "the realtor answered the popup question: read answer.json (choice yes or no) and carry on"
elif a.what == "feedback":
    base = (read("feedback.json") or {}).get("stamp")
    check = lambda: (read("feedback.json") or {}).get("stamp") not in (None, base)
    msg = "feedback from the interface: read feedback.json (action render = the realtor finished editing the draft: read edits.json, build FINAL into build_final, render, post ready; changes = apply the note, rebuild the draft or re-render, post again; final = done)"
else:
    base = (read("storyboard.json") or {}).get("user_stamp")      # the interface stamps every send; Claude's own writes never change it
    def check():
        sb = read("storyboard.json") or {}
        return sb.get("user_stamp") not in (None, base) and sb.get("state") in ("revised", "approved")
    msg = "storyboard changed by the realtor: read storyboard.json (state revised = apply their per-scene changes and post a new revision; approved = build)"

import atexit
beat = P / ".watching"      # tells the interface that Claude is listening (touched every 2 s, removed when this exits)
waiter = P / (".waiter-" + a.what)      # lets the studio's automatic mode see that a Claude Code session of the realtor's own is already waiting for this
atexit.register(lambda: (beat.unlink(missing_ok=True), waiter.unlink(missing_ok=True)))
end = time.time() + a.timeout
while time.time() < end:
    try: beat.write_text(str(time.time())); waiter.write_text(str(time.time()))
    except OSError: pass
    if check():
        s = (read("storyboard.json") or {}).get("state") if a.what == "storyboard" else ""
        c = (read("answer.json") or {}).get("choice") if a.what == "answer" else ""
        print(f"[{a.what}] {msg}" + (f" | state={s}" if s else "") + (f" | choice={c}" if c else ""), flush=True); sys.exit(0)
    time.sleep(2)
print(f"[{a.what}] timed out waiting", flush=True); sys.exit(1)
