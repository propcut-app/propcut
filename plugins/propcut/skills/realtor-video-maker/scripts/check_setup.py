#!/usr/bin/env python3
"""Checks what this computer still needs before PropCut can make a video.

Run it:  python check_setup.py        (prints a list; exit code 1 when something is missing)
The interface calls the same checks through GET /setup and shows what is missing.
Only looks at the computer: it never installs anything and never sends anything anywhere (install_deps.py installs the Python packages).
"""
import importlib.util, shutil, sys

PIP_NAMES = {"numpy": "numpy", "scipy": "scipy", "cv2": "opencv-python", "faster_whisper": "faster-whisper", "fontTools": "fonttools", "PIL": "pillow"}


def run():
    out = []
    def add(id_, label, ok, hint): out.append({"id": id_, "label": label, "ok": bool(ok), "hint": "" if ok else hint})
    add("claude", "Claude Code (does the editing)", shutil.which("claude"),
        "Install Claude Code, open it on this computer, then say: open PropCut. This page only collects your brief; Claude Code builds the video.")
    add("python", "Python 3.9 or newer", sys.version_info >= (3, 9), "Install Python 3 from python.org.")
    add("ffmpeg", "ffmpeg (video tools)", shutil.which("ffmpeg") and shutil.which("ffprobe"), "Install ffmpeg (ffmpeg.org). On Windows: winget install ffmpeg. On Mac: brew install ffmpeg.")
    add("node", "Node.js (preview and render)", shutil.which("node") and shutil.which("npx"), "Install Node.js from nodejs.org.")
    missing = [pip for mod, pip in PIP_NAMES.items() if importlib.util.find_spec(mod) is None]
    add("packages", "Python packages (" + ", ".join(PIP_NAMES.values()) + ")", not missing, "Run: python scripts/install_deps.py   (or: python -m pip install " + " ".join(missing) + ")")
    return out


if __name__ == "__main__":
    res = run()
    for r in res: print(("OK       " if r["ok"] else "MISSING  ") + r["label"] + ("" if r["ok"] else "\n         -> " + r["hint"]))
    sys.exit(0 if all(r["ok"] for r in res) else 1)
