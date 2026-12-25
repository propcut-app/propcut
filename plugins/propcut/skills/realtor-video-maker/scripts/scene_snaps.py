"""Scene preview frames: renders one real frame of every scene from the built draft (the same page that becomes the video),
so the interface shows the finished look of each scene, not a sketch.   usage: scene_snaps.py <project>
Writes <project>/build/snaps/<scene id>.jpg and build/snaps/index.json  {id: {file, t, label, start, end}}"""
import json, pathlib, subprocess, sys, shutil, os

P = pathlib.Path(sys.argv[1]); B = P / "build"; OUT = B / "snaps"
CLI = pathlib.Path(os.path.expanduser("~")) / ".claude" / "skills" / "hyperframes" / "scripts" / "plugin-cli.mjs"
rd = lambda f: json.loads(f.read_text(encoding="utf-8-sig"))
if not (B / "index.html").exists(): sys.exit("no build/index.html yet")
sb = rd(P / "storyboard.json"); scenes = [s for s in sb.get("scenes", []) if not s.get("removed")]
if not scenes: sys.exit("no scenes")
times = []
for s in scenes:
    d = float(s["end"]) - float(s["start"]); times.append(round(float(s["start"]) + min(1.8, max(.5, d * .62)), 2))
tmp = OUT / "_raw"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
cmd = ["node", str(CLI), "snapshot", str(B), "--at", ",".join(str(t) for t in times), "--out", str(tmp), "--keep", "--no-end", "--timeout", "120000"]
r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
idx = {}
for s, t in zip(scenes, times):
    name = f"at-{t:g}s.png"; src = tmp / name
    if not src.exists():
        c = [f for f in tmp.glob("at-*.png") if abs(float(f.stem[3:-1]) - t) < .01]
        if not c: continue
        src = c[0]
    dst = OUT / f"{s['id']}.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", "scale=540:-2", "-q:v", "3", str(dst)])
    if dst.exists(): idx[str(s["id"])] = {"file": f"snaps/{dst.name}", "t": t, "label": s.get("label", ""), "start": s["start"], "end": s["end"]}
shutil.rmtree(tmp, ignore_errors=True)
(OUT / "index.json").write_text(json.dumps({"built": __import__("time").time(), "scenes": idx}, indent=1), encoding="utf-8")
print(f"scene previews: {len(idx)}/{len(scenes)} frames -> build/snaps")
if r.returncode and not idx: print(r.stderr[-300:])
