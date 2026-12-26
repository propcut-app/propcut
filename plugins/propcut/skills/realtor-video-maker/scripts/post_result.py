#!/usr/bin/env python3
"""Tell the interface where the build stands, and show the finished video in its Preview tab.

Usage: post_result.py <project_dir> building [--note "Rendering scene 4 of 11"]
       post_result.py <project_dir> draft [--note "Your draft is ready to adjust"]
       post_result.py <project_dir> ready <video.mp4> [--note "What changed in this version"]
       post_result.py <project_dir> failed --note "What went wrong, in plain words"
`draft` = the editable draft built into <project>/build (NO render yet): the interface opens its Edit tab on it, where the realtor
moves text and photos, drags zooms and sets the colour look, then presses "Render final video" (feedback.json action=render).
`ready` copies the video to <project>/output/ (v1, v2, ... so earlier versions stay) and writes result.json;
the interface polls it, switches to the Preview tab and plays the file. Run `wait_for.py <project> feedback` afterwards.
"""
import argparse, json, pathlib, shutil, subprocess, sys, time

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("state", choices=["building", "draft", "ready", "failed"])
ap.add_argument("video", nargs="?"); ap.add_argument("--note", default=""); a = ap.parse_args(); import activity; activity.log(a.project, a.note or {"building": "Building", "draft": "Your draft is ready", "ready": "Your video is ready", "failed": "Something went wrong"}[a.state], {"building": "building", "draft": "draft", "ready": "ready", "failed": "building"}[a.state])
P = pathlib.Path(a.project); f = P / "result.json"
old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
doc = {"state": a.state, "note": a.note, "updated": time.time(), "versions": old.get("versions", [])}
if a.state == "ready":
    if not a.video: ap.error("ready needs the video file")
    src = pathlib.Path(a.video); (P / "output").mkdir(exist_ok=True)
    n = len(doc["versions"]) + 1; name = f"reel_v{n}.mp4"; shutil.copy(src, P / "output" / name)
    dur = None
    try: dur = round(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout.strip()), 1)
    except Exception: pass
    doc["versions"].append({"file": f"output/{name}", "version": n, "duration": dur, "bytes": src.stat().st_size, "note": a.note, "at": time.time()})
    doc["file"] = f"output/{name}"
f.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
if a.state == "draft":      # real preview frames of every scene for the interface (best effort)
    try: subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("scene_snaps.py")), str(P)], timeout=300)
    except Exception as e: print("scene previews skipped:", e)
if a.state == "ready":      # the look of this film is kept in the realtor's own library, by itself
    try: sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import library; library.record_film(a.project)
    except Exception as ex: print("library not updated:", ex)
print(f"result.json: {a.state}" + (f" -> {doc['file']}" if doc.get("file") and a.state == "ready" else ""))
