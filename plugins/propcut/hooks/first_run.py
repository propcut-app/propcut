#!/usr/bin/env python3
"""SessionStart hook: opens the PropCut interface once, right after the plugin is first used.

Why only once: opening a browser on every session would get in the way when the realtor just wants to chat.
After this first time the interface opens via /propcut (or by asking for a video).
What it runs: the bundled intake_server.py on 127.0.0.1 (your own computer only), nothing else, no network.
Output (stdout) is added to the session as context so Claude knows the page is open.
"""
import os, pathlib, subprocess, sys, datetime

root = pathlib.Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or pathlib.Path(__file__).resolve().parents[1])
home = pathlib.Path(os.environ.get("PROPCUT_HOME") or pathlib.Path.home() / ".propcut")
marker = home / "first_run_done"
if marker.exists():
    sys.exit(0)
server = root / "skills" / "realtor-video-maker" / "scripts" / "intake_server.py"
if not server.exists():
    sys.exit(0)
proj = pathlib.Path.home() / "PropCut-Video" / datetime.date.today().isoformat()
proj.mkdir(parents=True, exist_ok=True)
home.mkdir(parents=True, exist_ok=True)
kw = {}
if os.name == "nt":
    kw["creationflags"] = 0x00000008 | 0x00000200   # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP: survives the hook exiting
else:
    kw["start_new_session"] = True
log = open(home / "server.log", "ab")
subprocess.Popen([sys.executable, str(server), "--open", "--project", str(proj)], stdout=log, stderr=log, stdin=subprocess.DEVNULL, **kw)
marker.write_text(datetime.datetime.now().isoformat(), encoding="utf-8")
print(f"[PropCut] The interface was just opened in the user's web browser (first run). Project folder: {proj}. "
      f"Start the background watcher `python \"{root / 'skills' / 'realtor-video-maker' / 'scripts' / 'wait_for.py'}\" \"{proj}\" brief` "
      "so you are woken when they submit the brief, and say in one line what they can do on the page. Do not open it a second time.")
