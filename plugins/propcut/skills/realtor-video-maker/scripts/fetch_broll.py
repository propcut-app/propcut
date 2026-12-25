#!/usr/bin/env python3
"""Download ONE free-licence stock clip for a scene, and log where it came from.

Usage: fetch_broll.py <project_folder> <direct-video-url> --name phone_banking [--credit "Videographer name"] [--max-mb 150]

Standing permission (from the product owner): when the realtor's prompt asks for B-roll, or they pick "Stock B-roll" for a scene,
Claude downloads straight from the free sources below without asking again. This script keeps that safe:
  - https only, and only these hosts (also checked on every redirect): pexels.com, pixabay.com, mixkit.co, coverr.co
  - the response must be a video, at most --max-mb (default 150)
  - saved to <project>/assets_stock/<name>.<ext>; one line appended to <project>/stock_log.json (name, file, url, host, licence, bytes, time)
Prints a one-line summary Claude passes on to the realtor (what, where from, size).
"""
import argparse, json, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request

LICENSES = {"pexels.com": "Pexels License (free for commercial use, no attribution required)",
            "pixabay.com": "Pixabay Content License (free for commercial use, no attribution required)",
            "mixkit.co": "Mixkit Free License (free for commercial use, no attribution required)",
            "coverr.co": "Coverr License (free for commercial use)"}
EXT = {".mp4", ".webm", ".mov"}


def host_ok(url, allow=LICENSES):
    u = urllib.parse.urlparse(url); h = (u.hostname or "").lower()
    if h in ("127.0.0.1", "localhost"): return "127.0.0.1" in allow and u.scheme in ("http", "https")   # only when a test adds it to `allow`
    return u.scheme == "https" and any(h == d or h.endswith("." + d) for d in allow)


def licence_for(url, allow=LICENSES):
    h = (urllib.parse.urlparse(url).hostname or "").lower()
    return next((v for d, v in allow.items() if h == d or h.endswith("." + d)), "unknown")


def download(url, dest_dir, name, max_mb=150, allow=LICENSES):
    if not host_ok(url, allow): raise SystemExit(f"refused: {urllib.parse.urlparse(url).hostname} is not one of the free sources ({', '.join(LICENSES)})")

    class Guard(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not host_ok(newurl, allow): raise SystemExit("refused: redirect to a host that is not a free source: " + newurl)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    op = urllib.request.build_opener(Guard)
    rq = urllib.request.Request(url, headers={"User-Agent": "propcut-broll/1.0"})
    try: r = op.open(rq, timeout=60)
    except urllib.error.HTTPError as e: raise SystemExit(f"download failed: HTTP {e.code}")
    ct = (r.headers.get("Content-Type") or "").lower(); ext = pathlib.Path(urllib.parse.urlparse(r.geturl()).path).suffix.lower()
    if not (ct.startswith("video/") or ext in EXT): raise SystemExit(f"refused: not a video (content-type {ct or 'none'}); give the direct file link, not the web page")
    ext = ext if ext in EXT else ".mp4"
    n = int(r.headers.get("Content-Length") or 0)
    if n > max_mb << 20: raise SystemExit(f"refused: {n >> 20} MB is over the {max_mb} MB limit; pick a shorter or lower-resolution file")
    dest_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^\w.-]", "_", name).strip("._") or "broll"; dest = dest_dir / (safe + ext); tmp = dest.with_suffix(ext + ".part"); got = 0
    with open(tmp, "wb") as f:
        while True:
            c = r.read(1 << 20)
            if not c: break
            got += len(c)
            if got > max_mb << 20: f.close(); tmp.unlink(missing_ok=True); raise SystemExit(f"refused: file is larger than {max_mb} MB")
            f.write(c)
    if got < 10_000: tmp.unlink(missing_ok=True); raise SystemExit("download failed: file is empty")
    tmp.replace(dest); return dest, got


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("url"); ap.add_argument("--name", required=True)
    ap.add_argument("--credit", default=""); ap.add_argument("--max-mb", type=int, default=150); a = ap.parse_args(); import activity; activity.log(a.project, f"Downloading a free stock clip: {a.name}", "planning")
    P = pathlib.Path(a.project)
    dest, n = download(a.url, P / "assets_stock", a.name, a.max_mb)
    still = ""
    try:       # one frame of the clip for the Scenes tab (the interface shows it where the B-roll goes)
        import subprocess
        (P / "frames").mkdir(exist_ok=True); sn = "broll_" + dest.stem + ".jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "1", "-i", str(dest), "-frames:v", "1", "-vf", "scale=270:-2", "-q:v", "4", str(P / "frames" / sn)], check=True, timeout=60)
        still = "frames/" + sn
    except Exception:
        pass
    log = P / "stock_log.json"; rows = json.loads(log.read_text(encoding="utf-8")) if log.exists() else []
    rows = [x for x in rows if x["name"] != a.name] + [{"name": a.name, "file": f"assets_stock/{dest.name}", "url": a.url, "host": urllib.parse.urlparse(a.url).hostname,
                                                       "license": licence_for(a.url), "credit": a.credit, "still": still, "bytes": n, "at": time.time()}]
    log.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"downloaded {dest.name} ({n / 1048576:.1f} MB) from {urllib.parse.urlparse(a.url).hostname} | {licence_for(a.url)}")
