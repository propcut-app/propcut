#!/usr/bin/env python3
"""Owner only (not part of the product, never shipped): sign a release.

Run after you changed anything in plugins/propcut/ and raised the version, before you commit:

    python tools/release.py            # key from ~/.propcut-signing/release.key (or --key FILE)

It checks that VERSION, plugin.json and marketplace.json agree, normalises line endings (so the files git stores are exactly the
files that were hashed), writes MANIFEST.json (SHA-256 of every program file) and MANIFEST.sig (your signature of it), and checks the result.
The private key is the only thing that can make a release that customers' copies accept. Keep it off GitHub and back it up.
"""
import argparse, json, os, pathlib, sys

REPO = pathlib.Path(__file__).resolve().parent.parent
SKILL = REPO / "plugins/propcut/skills/realtor-video-maker"
sys.path.insert(0, str(SKILL / "scripts"))
import integrity as IG, sig25519 as S  # noqa: E402

TEXT = {".py", ".html", ".json", ".md", ".txt", ".css", ".js", ".svg"}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--key", default=str(pathlib.Path.home() / ".propcut-signing" / "release.key")); a = ap.parse_args()
    sk = bytes.fromhex(pathlib.Path(a.key).read_text().strip())
    if S.public_key(sk).hex() != IG.PUBLIC_KEY: sys.exit("This key does not match PUBLIC_KEY in scripts/integrity.py.")
    ver = (SKILL / "VERSION").read_text().strip()
    for f in (REPO / ".claude-plugin/marketplace.json", REPO / "plugins/propcut/.claude-plugin/plugin.json"):
        if f'"version": "{ver}"' not in f.read_text(encoding="utf-8"): sys.exit(f"{f.name} does not say version {ver}. Raise all three version numbers together.")
    for p in SKILL.rglob("*"):                         # LF line endings everywhere, so the bytes git stores are the bytes that were hashed
        if p.is_file() and p.suffix in TEXT and "__pycache__" not in p.parts and p.name not in ("MANIFEST.json", "MANIFEST.sig"):
            b = p.read_bytes()
            if b"\r\n" in b: p.write_bytes(b.replace(b"\r\n", b"\n"))
    mb = IG.build_manifest(SKILL, ver); (SKILL / "MANIFEST.json").write_bytes(mb); (SKILL / "MANIFEST.sig").write_text(S.sign(mb, sk).hex())
    r = IG.verify(SKILL)
    if not r["ok"]: sys.exit("Signed, but the check fails: " + json.dumps(r))
    print(f"Signed version {ver}: {len(json.loads(mb)['files'])} files. Now: git add -A && git commit && git push")


if __name__ == "__main__":
    main()
