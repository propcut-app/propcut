#!/usr/bin/env python3
"""Give every scene of storyboard.json a picture taken from the FINISHED film, so the page's Scenes tab shows what the realtor
actually got (a film made by the Lemo-Opuscar engine has no editable draft, so there are no draft snapshots to show).

Usage: film_thumbs.py <project_dir> <film.mp4>
Writes frames/<scene id>_film.jpg (one frame from the middle of each scene) and points each scene's `thumb` at it.
Only `thumb` changes: the storyboard state, revision and the realtor's edits stay as they are."""
import json, pathlib, subprocess, sys
if len(sys.argv) != 3: sys.exit(__doc__)
proj, film = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
f = proj / "storyboard.json"; d = json.loads(f.read_text(encoding="utf-8-sig")); (proj / "frames").mkdir(exist_ok=True)
n = 0
for s in d.get("scenes", []):
    t = (float(s.get("start", 0)) + float(s.get("end", 0))) / 2
    out = proj / "frames" / f"{s['id']}_film.jpg"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(film), "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "4", str(out)], capture_output=True)
    if r.returncode == 0 and out.is_file(): s["thumb"] = f"frames/{out.name}"; n += 1
f.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"); print(f"film_thumbs: {n} of {len(d.get('scenes', []))} scenes")
