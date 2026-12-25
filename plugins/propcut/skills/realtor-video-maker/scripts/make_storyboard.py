#!/usr/bin/env python3
"""Turn Claude's scene plan into storyboard.json + one thumbnail per scene, for the interface to show.

Usage: make_storyboard.py <project_dir> <scenes.json> [--source video.mp4] [--revision N] [--state draft]

scenes.json is a list; each scene:
  {"start": 0.0, "end": 3.9, "kind": "aroll|broll_full|broll_split|card_split|card_full|cta",
   "label": "Hook", "speech": "text spoken in this scene (from the transcript)",
   "onscreen": [{"text": "HIGH YIELD", "role": "hook|keyword|caption|connector|cta"}],
   "media": {"source": "aroll|stock|photo|card", "name": "kitchen.jpg or card title", "note": "why"},
   "zoom": "none|in|out|pulse", "look": "mono (Noir Doc only: the speaker scene turns black and white), \"\" otherwise", "why": "one-line reason for this choice"}
Thumbnails come from --source at the middle of each scene (for B-roll/cards pass "thumb_from" with another video
and "thumb_at" seconds, or put a ready image in <project>/frames/). They are written to <project>/frames/s<N>_r<rev>.jpg.
Revision N is bumped by Claude each time it re-plans after the realtor's notes; the realtor's own edits live in
each scene's "edit" object and "note" until Claude applies them.
"""
import argparse, json, pathlib, subprocess, time

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("scenes")
ap.add_argument("--source"); ap.add_argument("--revision", type=int, default=1); ap.add_argument("--state", default="draft")
a = ap.parse_args(); P = pathlib.Path(a.project); import activity; activity.log(P, "Writing your storyboard, scene by scene", "planning"); (P / "frames").mkdir(parents=True, exist_ok=True)
scenes = json.loads(pathlib.Path(a.scenes).read_text(encoding="utf-8")); out = []
_log = P / "stock_log.json"; STOCK = {x["name"]: x for x in (json.loads(_log.read_text(encoding="utf-8")) if _log.exists() else [])}
for i, s in enumerate(scenes, 1):
    thumb = s.get("thumb")
    if not thumb:
        src = s.get("thumb_from") or a.source; at = s.get("thumb_at", round((s["start"] + s["end"]) / 2, 2))
        if src:
            name = f"s{i}_r{a.revision}.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(at), "-i", str(src), "-frames:v", "1", "-vf", "scale=270:-2", "-q:v", "4", str(P / "frames" / name)], check=True)
            thumb = f"frames/{name}"
    _m = s.get("media") or {}
    if _m.get("source") == "stock" and _m.get("name") in STOCK and not _m.get("still"):
        _m = dict(_m, still=STOCK[_m["name"]].get("still", ""), file=STOCK[_m["name"]].get("file", "")); s = dict(s, media=_m)
    out.append({"id": f"s{i}", "start": s["start"], "end": s["end"], "kind": s["kind"], "label": s.get("label", f"Scene {i}"),
                "speech": s.get("speech", ""), "onscreen": s.get("onscreen", []), "media": s.get("media", {"source": "aroll"}),
                "zoom": s.get("zoom", "none"), "look": s.get("look", ""), "icons": s.get("icons", []), "overlays": s.get("overlays", []), "why": s.get("why", ""), "sfx": s.get("sfx", {"mute": False}), "thumb": thumb, "note": "", "removed": False})
doc = {"version": 1, "revision": a.revision, "state": a.state, "duration": out[-1]["end"] if out else 0, "scenes": out,
       "planned_at": time.time()}
prev = P / "storyboard.json"
if prev.exists():   # keep the realtor's stamp so wait_for.py does not fire on Claude's own write
    try: doc["user_stamp"] = json.loads(prev.read_text(encoding="utf-8")).get("user_stamp")
    except Exception: pass
prev.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"wrote {prev} | {len(out)} scenes | revision {a.revision} | state {a.state}"); activity.log(P, f"Storyboard ready: {len(out)} scenes" + (f" (revision {a.revision})" if a.revision and a.revision > 1 else ""), "planning")
