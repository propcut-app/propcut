#!/usr/bin/env python3
"""Shrink an uploaded video so that its short side is at most 1080 px, whatever it weighed.

  python compress_video.py <project_dir> <video file>

A 4K phone clip or a 20 GB camera file becomes a normal 1080p H.264 file (about 8 Mbps at most), which is all the
editor needs and is much faster to analyse and render. The file keeps its name and place; it is replaced only when
the new file is complete and smaller, so a failure never loses the original. Progress goes to <project>/compress.json
(read by the page through GET /compress) and to the activity feed. Never upscales. Needs ffmpeg and ffprobe.
"""
import json, os, pathlib, subprocess, sys, time

LIMIT = 1080            # short side, in pixels
KEEP_MBPS = 12          # a 1080p H.264 file under this is already light enough: leave it alone
CRF = "23"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
try:
    import activity
except Exception:       # the feed is optional
    activity = None


def _state(project, **kw):
    try:
        f = pathlib.Path(project) / "compress.json"
        cur = {}
        try: cur = json.loads(f.read_text(encoding="utf-8"))
        except Exception: pass
        cur.update(kw, updated=time.time())
        tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(cur), encoding="utf-8"); os.replace(tmp, f)
    except Exception:
        pass


def _say(project, text):
    if activity:
        activity.log(project, text, "video")


def probe(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,width,height,duration,bit_rate:stream_tags=rotate:stream_side_data=rotation:format=duration,bit_rate",
                        "-of", "json", str(src)], capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout or "{}")
    s = (d.get("streams") or [{}])[0]; fmt = d.get("format") or {}
    w, h = int(s.get("width") or 0), int(s.get("height") or 0)
    rot = 0
    try:
        rot = int(abs(float(((s.get("side_data_list") or [{}])[0]).get("rotation", (s.get("tags") or {}).get("rotate", 0)) or 0)))
    except Exception:
        pass
    if rot % 180 == 90: w, h = h, w          # ffmpeg turns the picture upright when it re-encodes, so judge the upright size
    dur = float(s.get("duration") or fmt.get("duration") or 0)
    br = int(s.get("bit_rate") or fmt.get("bit_rate") or 0)
    return {"codec": s.get("codec_name", ""), "w": w, "h": h, "dur": dur, "bps": br}


def target_size(w, h):
    short = min(w, h)
    if short <= LIMIT: return w, h
    k = LIMIT / short
    return max(2, int(round(w * k / 2)) * 2), max(2, int(round(h * k / 2)) * 2)


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB": return f"{n:.0f} {u}" if u in ("B", "KB") else f"{n:.1f} {u}"
        n /= 1024


def compress(project, src):
    project, src = pathlib.Path(project), pathlib.Path(src)
    name, before = src.name, src.stat().st_size
    ext = src.suffix.lower()
    base = {"state": "running", "name": name, "pct": 0, "before": before, "after": None, "note": "Checking your video"}
    _state(project, **base)
    try:
        p = probe(src)
        if not p["w"] or not p["h"]:
            _state(project, state="skipped", note="Could not read the video size, kept as it is"); return "skipped"
        if ext == ".webm":       # webm cannot hold H.264 and a new extension would break the name the page remembers
            _state(project, state="skipped", note="WebM kept as it is"); return "skipped"
        light = (min(p["w"], p["h"]) <= LIMIT and p["codec"] == "h264" and (p["bps"] or 0) <= KEEP_MBPS * 1_000_000)
        if light:
            _state(project, state="skipped", after=before, pct=100, width=p["w"], height=p["h"], note=f"Already {min(p['w'], p['h'])}p and light, kept as it is"); return "skipped"
        tw, th = target_size(p["w"], p["h"])
        _state(project, note=f"Making it {min(tw, th)}p")
        _say(project, f"Making your video lighter ({p['w']}x{p['h']} to {tw}x{th})")
        fmt = {".mov": "mov", ".mkv": "matroska"}.get(ext, "mp4")
        tmp = src.with_name(src.stem + ".compressing" + ext)
        cmd = ["ffmpeg", "-y", "-v", "error", "-nostdin", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0?",
               "-vf", f"scale={tw}:{th}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", CRF,
               "-maxrate", "10M", "-bufsize", "20M", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
               "-sn", "-dn", "-f", fmt, "-progress", "pipe:1", str(tmp)]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        last = 0
        for line in proc.stdout:
            if line.startswith("out_time_ms=") and p["dur"] > 0:
                try: pct = min(99, int(int(line.split("=", 1)[1]) / 1_000_000 / p["dur"] * 100))
                except ValueError: continue
                if pct != last and (pct - last >= 2 or pct >= 99):
                    last = pct; _state(project, pct=pct)
        err = proc.stderr.read(); proc.wait()
        if proc.returncode or not tmp.exists() or tmp.stat().st_size < 1024:
            tmp.unlink(missing_ok=True)
            _state(project, state="failed", note="Could not shrink the video, your original is kept"); _say(project, "Could not make the video lighter, using your original")
            return "failed:" + err[-200:]
        after = tmp.stat().st_size
        if after >= before:      # never swap a file for a bigger one
            tmp.unlink(missing_ok=True)
            _state(project, state="skipped", after=before, pct=100, width=p["w"], height=p["h"], note="Already small, kept as it is"); return "skipped"
        os.replace(tmp, src)
        _state(project, state="done", pct=100, after=after, width=tw, height=th, note=f"{human(before)} to {human(after)} ({min(tw, th)}p)")
        _say(project, f"Your video is lighter now: {human(before)} to {human(after)}")
        return "done"
    except Exception as e:
        try: (src.with_name(src.stem + ".compressing" + ext)).unlink(missing_ok=True)
        except Exception: pass
        _state(project, state="failed", note="Could not shrink the video, your original is kept")
        return "failed:" + str(e)


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    res = compress(sys.argv[1], sys.argv[2]); print(res)
    sys.exit(0 if not res.startswith("failed") else 1)
