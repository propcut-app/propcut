#!/usr/bin/env python3
"""Tell version 2 of the interface what happened to a reference link the realtor wants cloned.

Usage: reference_status.py <project_dir> <url> --status analyzing|cloned|partial|failed [--style STYLE_ID] [--note "plain words"]
The page shows each link with its status. Use `cloned` only when every visible element of the reference was rebuilt;
`partial` (with a note saying what is missing) otherwise; `failed` when the link could not be opened or has no video."""
import argparse, json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import library
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("url"); ap.add_argument("--status", required=True, choices=["analyzing", "cloned", "partial", "failed"])
ap.add_argument("--style", default=""); ap.add_argument("--accent", default=""); ap.add_argument("--title", default=""); ap.add_argument("--note", default=""); a = ap.parse_args()
f = pathlib.Path(a.project) / "references.json"
d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"links": []}
for x in d["links"]:
    if x["url"] == a.url:
        x.update({"status": a.status, "style": a.style, "note": a.note, "updated": time.time()}); break
else: d["links"].append({"url": a.url, "clone": True, "status": a.status, "style": a.style, "note": a.note, "updated": time.time()})
f.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"); print("reference:", a.status, a.url)
if a.status in ("cloned", "partial"):      # keep what was learned, so the same link is never studied twice
    try: library.upsert("reference", a.url, a.title, a.style, a.accent, a.note, a.status)
    except Exception as ex: print("library not updated:", ex)
