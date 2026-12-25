#!/usr/bin/env python3
"""SessionStart hook: keeps PropCut up to date without the realtor doing anything.

What it does: at most once every 24 hours it starts a quiet background job that runs Claude Code's own
`claude plugin marketplace update propcut-market` and `claude plugin update propcut@propcut-market`.
Those two commands only refresh this plugin from its own marketplace (the owner's GitHub repository).
The new version takes effect the next time Claude Code starts.
What it does not do: it prints nothing, never blocks the session, never touches the realtor's files or settings.
If `claude` is not on PATH or the computer is offline, it silently tries again the next day.
Log: ~/.propcut/update.log. Set PROPCUT_NO_UPDATE=1 to switch it off; PROPCUT_UPDATE_DRYRUN=1 only prints the commands.
"""
import datetime, os, pathlib, shutil, subprocess, sys, time

MARKET, PLUGIN = "propcut-market", "propcut@propcut-market"
home = pathlib.Path(os.environ.get("PROPCUT_HOME") or pathlib.Path.home() / ".propcut")
stamp, log = home / "last_update_check", home / "update.log"


def run_worker(claude):
    home.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"\n[{datetime.datetime.now().isoformat(timespec='seconds')}] checking for PropCut updates\n")
        for args in (["plugin", "marketplace", "update", MARKET], ["plugin", "update", PLUGIN]):
            try:
                r = subprocess.run([claude, *args], capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL)
                f.write(f"$ claude {' '.join(args)} -> exit {r.returncode}\n{(r.stdout or '')[-400:]}{(r.stderr or '')[-400:]}\n")
            except Exception as e:
                f.write(f"$ claude {' '.join(args)} -> {e}\n"); break


def main():
    if os.environ.get("PROPCUT_NO_UPDATE"):
        return
    claude = shutil.which("claude")
    if "--worker" in sys.argv:
        if claude: run_worker(claude)
        return
    if not claude:
        return
    home.mkdir(parents=True, exist_ok=True)
    if stamp.exists() and time.time() - stamp.stat().st_mtime < 24 * 3600:
        return
    stamp.write_text(datetime.datetime.now().isoformat(), encoding="utf-8")
    if os.environ.get("PROPCUT_UPDATE_DRYRUN"):
        print("would run:", claude, "plugin marketplace update", MARKET, "&&", claude, "plugin update", PLUGIN); return
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000   # detached, own group, no console window
    else:
        kw["start_new_session"] = True
    subprocess.Popen([sys.executable, str(pathlib.Path(__file__).resolve()), "--worker"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


try:
    main()
except Exception:
    pass   # an updater must never break a session
