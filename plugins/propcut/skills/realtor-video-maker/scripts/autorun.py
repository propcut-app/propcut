#!/usr/bin/env python3
"""Automatic mode: when the realtor presses Create video, the studio starts their own Claude Code in the background and it does the work.

Off until the realtor turns it on in the popup (one tick: they checked Anthropic's terms and may use their Claude Code this way). Nothing is ever ticked for them.
It uses their own Claude sign-in. It starts `claude -p` (headless) in the project folder, with a short list of allowed tools, one phase at a time:
  plan      a new brief.json            -> read it, study footage and links, write the scene plan (storyboard.json, state draft)
  revise    the realtor sent changes    -> apply them, post a new revision
  build     the realtor approved        -> engine, render, post the finished video
  feedback  notes / final from the page -> apply them
A phase is skipped when a Claude Code session of their own is already waiting for it (wait_for.py keeps `.waiter-<what>` fresh), so nothing is done twice.
Settings live in ~/.propcut/autorun.json, never in a project.
"""
import json, os, pathlib, shutil, subprocess, sys, threading, time

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent / "SKILL.md"
HOME = pathlib.Path(os.environ.get("PROPCUT_HOME") or pathlib.Path.home() / ".propcut")
CFG = HOME / "autorun.json"
STATE = {"phase": "", "note": "", "running": False}
ALLOWED = ",".join(["Read", "Write", "Edit", "Glob", "Grep", "WebFetch", "WebSearch", "Skill", "Bash(python:*)", "Bash(python3:*)", "Bash(py:*)",
                    "Bash(node:*)", "Bash(npm:*)", "Bash(npx:*)", "Bash(ffmpeg:*)", "Bash(ffprobe:*)", "Bash(sh:*)"])
PHASE_TIMEOUT = 3 * 3600


def get():
    try: d = json.loads(CFG.read_text(encoding="utf-8"))
    except Exception: d = {}
    return {"enabled": bool(d.get("enabled")), "decided": "enabled" in d, "acked": bool(d.get("acked"))}


def set_enabled(enable, ack):
    """Turning it on needs the realtor's own tick (ack). Raises ValueError with a plain message otherwise."""
    if enable:
        if not ack: raise ValueError("Tick the box first: it says you checked Anthropic's terms and may use your Claude Code this way.")
        if not find_claude(): raise ValueError("Claude Code was not found on this computer. Install it from claude.com/claude-code, sign in once, then try again.")
    HOME.mkdir(parents=True, exist_ok=True)
    CFG.write_text(json.dumps({"enabled": bool(enable), "acked": bool(enable and ack), "stamp": time.time()}), encoding="utf-8")
    return get()


def find_claude():
    exe = shutil.which("claude")
    if exe: return exe
    home = pathlib.Path.home()
    for p in (home / ".local" / "bin" / "claude.exe", home / ".local" / "bin" / "claude", home / ".claude" / "local" / "claude", pathlib.Path("/usr/local/bin/claude"), pathlib.Path("/opt/homebrew/bin/claude")):
        if p.is_file(): return str(p)
    return None


def _read(project, name):
    try: return json.loads((project / name).read_text(encoding="utf-8-sig"))
    except Exception: return None


def waiter_alive(project, what):
    """a Claude Code session of the realtor's own is waiting for this event (wait_for.py refreshes the file every 2 s)"""
    try: return time.time() - (project / (".waiter-" + what)).stat().st_mtime < 8
    except OSError: return False


def brief_hash(project):
    """what the realtor asked for, without the time stamps: two identical briefs give the same value"""
    import hashlib
    b = _read(project, "brief.json")
    if not isinstance(b, dict): return ""
    b = {k: v for k, v in b.items() if k not in ("submitted_at", "created", "stage")}
    return hashlib.sha1(json.dumps(b, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def next_phase(project, st):
    """-> (phase, stamp) or None"""
    b = _read(project, "brief.json") or {}
    sub = b.get("submitted_at")
    if sub and sub > st.get("brief", 0) and not waiter_alive(project, "brief"): return "plan", sub
    sb = _read(project, "storyboard.json") or {}
    us = sb.get("user_stamp")
    if us and us != st.get("sb") and sb.get("state") in ("revised", "approved") and not waiter_alive(project, "storyboard"):
        return ("build" if sb.get("state") == "approved" else "revise"), us
    fb = (_read(project, "feedback.json") or {}).get("stamp")
    if fb and fb != st.get("fb") and not waiter_alive(project, "feedback"): return "feedback", fb
    return None


def _prompt(project, phase):
    head = (f"You are PropCut's engine, running unattended for a realtor who pressed a button in the PropCut page. Nobody reads this chat, so never ask questions here and never wait for an answer. "
            f"First read {SKILL} and follow it for everything below. Project folder: {project}. Work only inside that folder and the skill's own folders. "
            "Do not start wait_for.py watchers: the page's server starts the next phase by itself. Keep the realtor informed with activity.py and progress.py as the skill says, in plain words. "
            "There is no browser here, and a page title alone never tells you a reference's style. For every reference link run `python <skill>/scripts/study_reference.py <project> <url>` (it saves a study copy of the video and cuts frames), then Read its contact sheet and several frames and describe what you really see: fonts, text size and case, colours, backgrounds, cards, transitions, motion. Choose the style from that, not from the title, and let two different links give different results when they look different. Check the library first; only if the script reports ok false, mark the link partial or failed with that honest reason. "
            "CLONE RULE (the most important promise of this product): when the brief has reference links or style is clone, the video must be a faithful clone of what the reference looks like AND must do everything the realtor's prompt says. In the plan phase, after studying the frames, write clone_spec.md in the project: one numbered, checkable line per visible element of the reference (font look and weight, text size and case, how many words per chunk, colours, background, card shapes, every transition type, camera moves, zoom or blur reveals, icons, sound feel) and one line per instruction in the realtor's prompt. Use the closest engine style only as a starting base; where it cannot do an item, make the style your own (the engine can build a custom style from a blank page) instead of dropping the item. Show the realtor the main points in the plan's notes. "
            "Never invent numbers or facts. English on-screen text unless the speech is in another language. ")
    body = {
        "plan": "Phase PLAN. brief.json is new. Do steps B and C of Step 0: read the brief, cut and transcribe the footage (analyze_speech.py as the skill describes), study the reference links, choose the closest style, write scenes.json and run make_storyboard.py --revision 1 so storyboard.json has state draft. Then stop. Do not build or render.",
        "revise": "Phase REVISE. The realtor sent changes in storyboard.json (state revised). Apply every per-scene change as step D says and post the next revision with state draft and fresh thumbnails. Then stop.",
        "build": "Phase BUILD. The realtor approved storyboard.json. Do the VIDEO ENGINE steps 3 and 4: invoke the propcut-engine skill with the approved scenes and clone_spec.md (every line is a requirement), render the video, Before posting ready, run a clone check: cut 12 frames from the finished video, Read them next to the reference sheet and clone_spec.md, tick each line honestly, fix and re-render what is missing (up to 2 rounds), then put the real ticked list, with anything still not matched, in the post_result note. Never claim a match you did not see. Then run film_thumbs.py and post_result.py ready. If it fails, run post_result.py failed with a plain note. Then stop.",
        "feedback": "Phase FEEDBACK. The realtor sent feedback.json. Apply it as steps E.4 to E.7 say (changes: apply the note and post a new version; final: nothing to do). Then stop.",
    }[phase]
    return head + body


def _log(project, text, step="received"):
    try:
        import activity as ACT
        ACT.log(project, text, step)
    except Exception: pass


CHILD = {"p": None}


def stop(wait=15):
    """the realtor gave up on this project: end Claude Code and everything it started (renders, ffmpeg) and wait until the loop is free"""
    STATE["abort"] = True
    p = CHILD.get("p")
    if p is not None and p.poll() is None:
        try:
            if os.name == "nt": subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=20)
            else: p.kill()
        except Exception: pass
    t0 = time.time()
    while STATE.get("running") and time.time() - t0 < wait: time.sleep(0.3)
    STATE["abort"] = False
    return not STATE.get("running")


def run_phase(project, phase):
    exe = find_claude()
    if not exe:
        _log(project, "Claude Code was not found, so nothing started. Install it and sign in, then press Create again", "received"); return False
    home = pathlib.Path.home()
    dirs = [str(HERE.parent)] + [str(p) for p in (home / ".claude", home / "lemo-opuscar", home / "lemo-my-styles", HOME) if p.exists()]
    cmd = [exe, "-p", "--allowedTools", ALLOWED]
    for d in dirs: cmd += ["--add-dir", d]
    log = open(project / "autorun.log", "a", encoding="utf-8", errors="replace"); log.write(f"\n=== {phase} {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n"); log.flush()
    flags = 0x08000000 if os.name == "nt" else 0       # no console window
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, text=True, encoding="utf-8", cwd=str(project), creationflags=flags)
        CHILD["p"] = p; p.stdin.write(_prompt(project, phase)); p.stdin.close()
        try: code = p.wait(timeout=PHASE_TIMEOUT)
        except subprocess.TimeoutExpired: p.kill(); code = -1
    except OSError as e:
        log.write(f"could not start: {e}\n"); log.close(); return False
    log.close(); CHILD["p"] = None
    if STATE.get("abort"): return False      # the realtor started over: write nothing into the project any more
    if code != 0:
        _log(project, "Claude Code stopped before it finished. Press Create again, or open autorun.log in the project folder", "received")
        try: subprocess.run([sys.executable, str(HERE / "post_result.py"), str(project), "failed", "--note", "Claude Code stopped before it finished. Try again."], capture_output=True, timeout=30)
        except Exception: pass
    return code == 0


def loop(project_getter):
    """runs forever in a thread of the server: when automatic mode is on, starts the next phase as soon as the page asks for it"""
    st_file_name = "autorun_state.json"
    while True:
        time.sleep(3)
        try:
            if not get()["enabled"]: continue
            project = pathlib.Path(project_getter())
            try: (project / ".watching").write_text(str(time.time()))      # the page shows "Claude is listening"
            except OSError: pass
            if STATE["running"]: continue
            f = project / st_file_name
            if not f.exists():      # first look: what is already there counts as seen, except a brief nobody started on
                b = _read(project, "brief.json") or {}; pg = _read(project, "progress.json") or {}
                started = bool(pg) and pg.get("updated", 0) >= (b.get("submitted_at") or 0)
                st = {"brief": (b.get("submitted_at") or 0) if started else 0, "sb": (_read(project, "storyboard.json") or {}).get("user_stamp"), "fb": (_read(project, "feedback.json") or {}).get("stamp")}
                f.write_text(json.dumps(st))
            st = json.loads(f.read_text(encoding="utf-8"))
            nxt = next_phase(project, st)
            if not nxt: continue
            phase, stamp = nxt
            if phase == "plan":      # the same brief sent twice (Create pressed again) is not planned again: that would throw away a plan the realtor already approved
                h = brief_hash(project)
                if h and h == st.get("bh"): st["brief"] = stamp; f.write_text(json.dumps(st)); continue
                st["bh"] = h
            st[{"plan": "brief", "revise": "sb", "build": "sb", "feedback": "fb"}[phase]] = stamp; f.write_text(json.dumps(st))
            STATE.update(running=True, phase=phase, note="working")
            _log(project, {"plan": "Claude Code started on your brief", "revise": "Claude Code is applying your changes", "build": "Claude Code started building your video", "feedback": "Claude Code is applying your notes"}[phase], "received")
            try: run_phase(project, phase)
            finally: STATE.update(running=False, phase="", note="")
        except Exception:
            STATE.update(running=False)


def start(project_getter):
    threading.Thread(target=loop, args=(project_getter,), daemon=True).start()
