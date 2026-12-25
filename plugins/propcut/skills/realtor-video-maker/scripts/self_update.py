#!/usr/bin/env python3
"""Keeps PropCut up to date and puts it back to the owner's signed release when something was changed.

Updates (zip installs only, i.e. when `zip-install.flag` is in the install folder; Claude Code's marketplace updates its own copies):
  at most every 6 hours, in the background when the interface starts, it reads the newest version number from the owner's
  GitHub repository and, if newer, downloads the repository archive over HTTPS.
Restores (every install, when the interface starts and the files do not match the signed release):
  downloads the archive and puts every program file back, removing files that were added.
Before anything is written the archive must pass three checks: MANIFEST.json carries the owner's signature (integrity.py),
every file in the archive has exactly the SHA-256 listed there, and every path stays inside this folder. Old files are kept in
`.backup/`; if anything fails halfway the old files are put back.
It never touches your projects, profile or smtp.json, never writes launcher files (.bat, .command, .sh, .exe, .ps1) and sends
nothing about you (an ordinary download of a public file: GitHub sees an IP address, as with any web page).
Switch updates off: PROPCUT_NO_UPDATE=1, or delete `zip-install.flag`. (Restoring signed files stays on.)
Run by hand:   python self_update.py [--force] [--repair]
"""
import io, json, os, pathlib, shutil, sys, time, urllib.request, zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import integrity as IG  # noqa: E402

ROOT = IG.ROOT
REPO, BRANCH = "propcut-app/propcut", "main"
SUB = "plugins/propcut/skills/realtor-video-maker/"           # where this folder lives inside the repository
BLOCK = {".bat", ".cmd", ".command", ".sh", ".exe", ".ps1", ".dll", ".scr", ".msi", ".vbs", ".lnk"}
MAX_ZIP, MAX_FILE = 40 << 20, 20 << 20


def raw_url(): return os.environ.get("PROPCUT_UPDATE_RAW") or f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{SUB}VERSION"
def zip_url(): return os.environ.get("PROPCUT_UPDATE_ZIP") or f"https://codeload.github.com/{REPO}/zip/refs/heads/{BRANCH}"


def vtuple(s):
    import re
    return tuple(int(x) for x in re.findall(r"\d+", s or "")) or (0,)


def local_version(root=ROOT):
    try: return (root / "VERSION").read_text(encoding="utf-8").strip()
    except OSError: return "0"


def enabled(root=ROOT):
    return not os.environ.get("PROPCUT_NO_UPDATE") and (root / "zip-install.flag").exists()


def _get(url, limit):
    if not (url.startswith("https://") or url.startswith("http://127.0.0.1")): raise ValueError("update address must be https")      # plain http only for the local test server
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "PropCut-updater"}), timeout=20) as r:
        data = r.read(limit + 1)
    if len(data) > limit: raise ValueError("download too large")
    return data


def _safe_target(root, rel):
    p = pathlib.PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or any(":" in x for x in p.parts) or p.suffix.lower() in BLOCK or not IG.in_scope(rel): return None
    t = (root / pathlib.Path(*p.parts)).resolve()
    try: t.relative_to(root.resolve())
    except ValueError: return None
    return t


def apply_archive(data, root=ROOT, allow_same=False):
    """Make root match the signed release inside the archive. Returns its version. Rolls back on any error."""
    z = zipfile.ZipFile(io.BytesIO(data)); names = z.namelist()
    if not names: raise ValueError("empty archive")
    base = names[0].split("/")[0] + "/" + SUB
    try: mb = z.read(base + "MANIFEST.json"); sg = z.read(base + "MANIFEST.sig").decode("utf-8")
    except KeyError: raise ValueError("archive has no signed manifest")
    if not IG.manifest_ok(mb, sg): raise ValueError("signature check failed: not a release signed by the owner")
    man = json.loads(mb.decode("utf-8")); new_ver = str(man["version"]); files = man["files"]
    if not allow_same and vtuple(new_ver) <= vtuple(local_version(root)): raise ValueError("not newer")
    plan = []
    for rel, digest in files.items():
        t = _safe_target(root, rel)
        if t is None: raise ValueError(f"unsafe or unexpected path in release: {rel}")
        try: data_ = z.read(base + rel)
        except KeyError: raise ValueError(f"release is missing {rel}")
        if len(data_) > MAX_FILE or IG.sha(data_) != digest: raise ValueError(f"file does not match the signed list: {rel}")
        plan.append((rel, t, data_))
    bk = root / ".backup"; shutil.rmtree(bk, ignore_errors=True); done, removed = [], []
    try:
        for rel, t, data_ in plan:
            if t.exists() and IG.sha(t.read_bytes()) == files[rel]: continue          # already right
            if t.exists(): b = bk / rel; b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(t, b)
            t.parent.mkdir(parents=True, exist_ok=True); tmp = t.with_name(t.name + ".new"); tmp.write_bytes(data_); os.replace(tmp, t); done.append((rel, t))
        for rel in sorted(set(IG.scan(root)) - set(files)):                              # files that are not part of the release: take them away (kept in .backup)
            t = _safe_target(root, rel) or (root / rel)
            b = bk / rel; b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(t, b); t.unlink(); removed.append((rel, t))
        (root / "MANIFEST.json").write_bytes(mb); (root / "MANIFEST.sig").write_text(sg, encoding="utf-8")
    except Exception:
        for rel, t in done:
            b = bk / rel
            if b.exists(): shutil.copy2(b, t)
            else: t.unlink(missing_ok=True)
        for rel, t in removed: shutil.copy2(bk / rel, t)
        raise
    return new_ver


def _log(msg):
    try:
        home = pathlib.Path(os.environ.get("PROPCUT_HOME") or pathlib.Path.home() / ".propcut"); home.mkdir(parents=True, exist_ok=True)
        with open(home / "update.log", "a", encoding="utf-8") as f: f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {msg}\n")
    except Exception: pass


def repair(root=ROOT):
    """Put every program file back to the newest signed release. -> {"restored": version or None, "error": text or None}. Never raises."""
    try:
        v = apply_archive(_get(zip_url(), MAX_ZIP), root, allow_same=True); _log(f"restored signed files, version {v}"); return {"restored": v, "error": None}
    except Exception as e:
        _log(f"restore failed: {e}"); return {"restored": None, "error": str(e)[:200]}


def check_and_update(root=ROOT, force=False):
    """-> {"enabled", "current", "latest", "updated_to", "error"}. Never raises."""
    cur = local_version(root); out = {"enabled": enabled(root), "current": cur, "latest": None, "updated_to": None, "error": None}
    if not out["enabled"]: return out
    home = pathlib.Path(os.environ.get("PROPCUT_HOME") or pathlib.Path.home() / ".propcut"); stamp = home / "last_self_update"
    try:
        if not force and stamp.exists() and time.time() - stamp.stat().st_mtime < 6 * 3600: return out
        home.mkdir(parents=True, exist_ok=True); stamp.write_text(time.strftime("%Y-%m-%dT%H:%M:%S"), encoding="utf-8")
        latest = _get(raw_url(), 64).decode("utf-8").strip(); out["latest"] = latest
        if vtuple(latest) > vtuple(cur):
            out["updated_to"] = apply_archive(_get(zip_url(), MAX_ZIP), root); _log(f"updated {cur} -> {out['updated_to']}")
    except Exception as e:
        out["error"] = str(e)[:200]; _log(f"update failed: {e}")
    return out


if __name__ == "__main__":
    print(json.dumps(repair() if "--repair" in sys.argv else check_and_update(force="--force" in sys.argv), indent=2))
