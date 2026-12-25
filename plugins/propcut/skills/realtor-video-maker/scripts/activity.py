#!/usr/bin/env python3
"""The live activity feed shown on the PropCut page: one plain-words line for everything that happens while a video is made.

In code:   import activity; activity.log(project_dir, "Listening to your video", step="reading")
By hand:   python activity.py <project_dir> "Choosing the opening shot"  [--step planning]
Lines go to <project>/activity.jsonl (the page reads them through GET /activity). Never raises: a log problem must not stop a build.
Keep each line short and in words a realtor understands (what is happening, not which script runs).
"""
import json, pathlib, sys, time

KEEP = 400      # the file is trimmed to the newest KEEP lines once it grows past KEEP + 100


def log(project, text, step=""):
    try:
        text = " ".join(str(text).split())[:240]
        if not text: return
        f = pathlib.Path(project) / "activity.jsonl"
        if f.exists():
            lines = f.read_text(encoding="utf-8").splitlines()
            if lines and json.loads(lines[-1]).get("text") == text: return          # the same line twice in a row adds nothing
            if len(lines) > KEEP + 100: f.write_text("\n".join(lines[-KEEP:]) + "\n", encoding="utf-8")
        with open(f, "a", encoding="utf-8") as fh: fh.write(json.dumps({"t": time.time(), "step": step, "text": text}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def read(project, since=0):
    """-> (items from index `since` on, total number of lines). Each item has its own number in 'n'."""
    try: lines = (pathlib.Path(project) / "activity.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError: return [], 0
    out = []
    for n, ln in enumerate(lines):
        if n < since: continue
        try: d = json.loads(ln); d["n"] = n; out.append(d)
        except ValueError: pass
    return out[-200:], len(lines)


if __name__ == "__main__":
    args = sys.argv[1:]; step = ""
    if "--step" in args: i = args.index("--step"); step = args[i + 1]; del args[i:i + 2]
    if len(args) < 2: sys.exit("usage: activity.py <project_dir> \"text\" [--step STEP]")
    log(args[0], args[1], step)
