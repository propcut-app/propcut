#!/usr/bin/env python3
"""Get a reference link's video onto the realtor's computer so its frames can be looked at.

Usage: study_reference.py <project_dir> <url> [--frames 12]

Why: a link such as a Pinterest pin only shows a title to a plain page reader. The video itself is
named inside the page, so this script finds it, saves a copy for study only (never used in the
realtor's video), and cuts evenly spaced frames plus one contact sheet. Read the contact sheet and
frames with the Read tool to see the real transitions, type, colours and motion.

Writes <project>/references/<id>/: ref.mp4, frames/f01.jpg ..., sheet.jpg, info.json.
Prints one JSON line (ok, title, duration, sheet, frames, captions). Never fails the run: when the
video cannot be found it prints ok false with a reason, and the reference is then 'partial' or 'failed'."""
import argparse, hashlib, html, json, pathlib, re, shutil, subprocess, sys, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
MAX_BYTES = 80 * 1024 * 1024


def get(url, limit=None, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        final = r.geturl()
        data = r.read(limit + 1) if limit else r.read()
    if limit and len(data) > limit:
        raise ValueError("file is larger than the limit")
    return final, data


def find_video(page):
    """Return (mp4 url, captions url, title) found in a page's text."""
    text = page.replace("\\u002F", "/").replace("\\/", "/")
    mp4 = None
    cands = re.findall(r"https://v\d*\.pinimg\.com/videos/[^\"'\\\s<>]+?\.mp4", text)
    if not cands:
        cands = re.findall(r"https?://[^\"'\\\s<>]+?\.mp4(?:\?[^\"'\\\s<>]*)?", text)
    def rank(u):  # prefer a mid size: sharp enough to read type, small enough to fetch fast
        m = re.search(r"_(\d+)w\.mp4", u)
        w = int(m.group(1)) if m else 720
        return (abs(w - 720), len(u))
    if cands:
        mp4 = sorted(set(cands), key=rank)[0]
    cap = re.search(r"https://v\d*\.pinimg\.com/videos/captions/[^\"'\\\s<>]+?\.vtt", text)
    t = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]*)"', text) or re.search(r"<title>([^<]*)</title>", text)
    return mp4, (cap.group(0) if cap else None), html.unescape(t.group(1)).strip() if t else ""


def vtt_text(raw):
    out = []
    for ln in raw.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("WEBVTT") or "-->" in ln or ln.isdigit():
            continue
        out.append(re.sub(r"<[^>]+>", "", ln))
    return " ".join(out)[:1500]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("url"); ap.add_argument("--frames", type=int, default=12)
    a = ap.parse_args()
    ident = hashlib.sha1(a.url.encode()).hexdigest()[:10]
    out = pathlib.Path(a.project) / "references" / ident
    done = out / "info.json"
    if done.exists():  # already studied: the same link is never fetched twice
        print(done.read_text(encoding="utf-8")); return
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print(json.dumps({"ok": False, "reason": "ffmpeg is not installed"})); return
    out.mkdir(parents=True, exist_ok=True)
    info = {"ok": False, "url": a.url, "id": ident}
    try:
        final, data = get(a.url, limit=6 * 1024 * 1024)
        if final.lower().split("?")[0].endswith(".mp4"):
            mp4, cap, title = final, None, ""
        else:
            mp4, cap, title = find_video(data.decode("utf-8", "replace"))
        info["title"] = title
        if not mp4:
            info["reason"] = "the page has no video file in it (a private or image-only link)"
            print(json.dumps(info)); return
        _, vid = get(mp4, limit=MAX_BYTES, timeout=90)
        (out / "ref.mp4").write_bytes(vid)
        if cap:
            try: info["captions"] = vtt_text(get(cap, limit=300_000)[1].decode("utf-8", "replace"))
            except Exception: pass
    except Exception as e:
        info["reason"] = f"could not download the video ({type(e).__name__}: {e})"
        print(json.dumps(info)); return
    pr = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height", "-of", "json", str(out / "ref.mp4")])
    try:
        j = json.loads(pr.stdout); dur = float(j["format"]["duration"])
        st = [s for s in j.get("streams", []) if s.get("width")][0]; info["width"], info["height"] = st["width"], st["height"]
    except Exception:
        info["reason"] = "the downloaded file is not a readable video"; print(json.dumps(info)); return
    info["duration"] = round(dur, 1)
    fdir = out / "frames"; fdir.mkdir(exist_ok=True)
    n = max(4, min(a.frames, 24))
    frames = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        f = fdir / f"f{i + 1:02d}.jpg"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(out / "ref.mp4"), "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "3", str(f)])
        if f.exists(): frames.append(str(f))
    cols = 4
    if frames:
        rows = (len(frames) + cols - 1) // cols
        run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i", str(fdir / "f%02d.jpg"), "-vf", f"scale=320:-2,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", str(out / "sheet.jpg")])
    info.update(ok=bool(frames), frames=frames, sheet=str(out / "sheet.jpg") if (out / "sheet.jpg").exists() else "")
    info["note"] = "Study copy only: look at it, never put it in the realtor's video."
    done.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
