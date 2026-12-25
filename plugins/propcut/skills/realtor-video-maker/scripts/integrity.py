#!/usr/bin/env python3
"""Checks that this copy of PropCut is exactly the release the owner signed.

A release carries MANIFEST.json (the SHA-256 of every program file) and MANIFEST.sig (the owner's signature of that list).
This module checks the signature with the owner's public key (below), then compares every file on disk with the list:
  modified  a program file was changed          missing  a program file was deleted          extra  a file was added
Used when the interface starts (intake_server.py) and by self_update.py, which restores the signed files when something differs.
Not covered: your projects, your profile, mail settings (smtp.json), and the launchers (a launcher change needs a new zip).
Be honest about the limit: this stops accidental and casual changes and puts everything back automatically; it cannot stop
someone who rewrites this very check, because the code runs on their computer. The licence forbids modifying the product.
"""
import hashlib, json, os, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sig25519  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUBLIC_KEY = "dc8bc7d239d5fb3771fb0d3dfe780967ad72465e46c17e165d367a1c5afef288"      # the owner's release key (public half)
SKIP_DIRS = {"__pycache__", ".backup", ".git"}
SKIP_NAMES = {"zip-install.flag", "smtp.json", "help_messages.jsonl", "START-HERE.txt", "MANIFEST.json", "MANIFEST.sig",
              "open_propcut.bat", "open_propcut.command", "open_propcut.bat.txt", "open_propcut.command.txt"}
SKIP_SUFFIX = {".pyc", ".new", ".part"}


def in_scope(rel):
    """Is this relative path (posix style) a program file that the manifest covers?"""
    p = pathlib.PurePosixPath(rel)
    return not (p.name in SKIP_NAMES or p.suffix in SKIP_SUFFIX or p.name.startswith(".") or any(x in SKIP_DIRS or x.startswith(".") for x in p.parts[:-1]))


def sha(data): return hashlib.sha256(data).hexdigest()


def scan(root=ROOT):
    """-> {relative path: sha256} for every program file under root."""
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS and not d.startswith(".")]
        for f in fn:
            rel = pathlib.Path(dp, f).relative_to(root).as_posix()
            if in_scope(rel): out[rel] = sha(pathlib.Path(dp, f).read_bytes())
    return out


def manifest_ok(manifest_bytes, sig_hex):
    try: return sig25519.verify(bytes.fromhex(sig_hex.strip()), manifest_bytes, bytes.fromhex(PUBLIC_KEY))
    except ValueError: return False


def verify(root=ROOT):
    """-> {"ok", "signature_ok", "version", "modified": [], "missing": [], "extra": []}. Never raises."""
    res = {"ok": False, "signature_ok": False, "version": None, "modified": [], "missing": [], "extra": []}
    try:
        mb = (root / "MANIFEST.json").read_bytes(); sg = (root / "MANIFEST.sig").read_text(encoding="utf-8")
        if not manifest_ok(mb, sg): return res
        res["signature_ok"] = True; man = json.loads(mb.decode("utf-8")); res["version"] = man.get("version"); files = man["files"]
        have = scan(root)
        res["missing"] = sorted(f for f in files if f not in have); res["extra"] = sorted(f for f in have if f not in files)
        res["modified"] = sorted(f for f in files if f in have and have[f] != files[f])
        res["ok"] = not (res["missing"] or res["extra"] or res["modified"])
    except Exception:
        pass
    return res


def build_manifest(root, version):
    """Owner's release tool: the bytes of MANIFEST.json for the files now in root."""
    return (json.dumps({"version": version, "files": dict(sorted(scan(root).items()))}, indent=1, sort_keys=True) + "\n").encode("utf-8")


if __name__ == "__main__":
    r = verify(); print(json.dumps(r, indent=2)); sys.exit(0 if r["ok"] else 1)
