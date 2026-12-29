#!/usr/bin/env python3
"""Local intake server for the realtor interface.

Usage: intake_server.py [--project DIR] [--port 8765]

Serves ui/index.html on http://127.0.0.1:<port> and stores what the realtor gives it inside the project folder:
  PUT  /upload/<video|photos|logo|music|attach>/<filename>   raw file body  -> <project>/uploads/<kind>/<filename>
  POST /brief                                         JSON           -> <project>/brief.json and <project>/sound.json
  POST /storyboard                                    JSON           -> <project>/storyboard.json (the realtor's per-scene revisions / approval)
  GET  /storyboard, /styles.json, /frames/<f>, /uploads/photos/<f>      read-only helpers for the interface
  GET  /result, /output/<file>.mp4 (Range)             the finished video for the Preview tab; POST /feedback = changes | final | render
  GET  /build/<file>                                  the editable draft (<project>/build) shown live in the Edit tab; read-only, media + page files only
  GET/POST /edits                                     the realtor's own edits (text/photo position and size, zooms, colour look) -> <project>/edits.json
  GET  /state                                         JSON           -> saved brief + the files already uploaded
  GET  /, /home, /studio, /terms, /v2, /classic                landing page, studio (workspace layout), terms, previous layout, original layout
  POST /help                                          landing-page Help form: saved to ~/PropCut-Video/help/help_messages.jsonl, emailed when smtp.json exists
  GET /edl, POST /edl                                 proposed cuts (work/edl.json) for the review panel; POST changes only the enabled flags
  GET /broll                                          broll_suggestions.json
  GET/POST /library                                   your own library of reference links and styles (~/.propcut/library.json, never inside a project)
  GET/POST /references                                reference links to clone ({"links":[{"url","clone"}]}) <-> <project>/references.json (Claude writes the status of each)
Binds to 127.0.0.1 only (your footage stays on the computer; the pages themselves load fonts and an animation library from the internet), accepts only these kinds, and never writes outside <project>/uploads.
Claude then reads <project>/brief.json. Stop the server with Ctrl+C or by killing the process that started it.
"""
import argparse, json, os, pathlib, re, socket, sys, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
import threading
import activity as ACT
import library as LIB
import autorun as AUTO
REBUILD_LOCK = threading.Lock()
REBUILD_STATE = {"busy": False}
UI = HERE.parent / "ui" / "index.html"
UI3 = HERE.parent / "ui" / "v2b.html"      # workspace layout (rail, stage, inspector): the main interface at /
UIH = HERE.parent / "ui" / "home.html"      # landing page at /
UIT = HERE.parent / "ui" / "terms.html"     # terms of use at /terms
UI2 = HERE.parent / "ui" / "v2.html"      # version 2: describe the video in a prompt, paste reference links to clone. The classic interface (UI) stays as it is.
KINDS = {"video", "photos", "logo", "music", "fonts", "assets", "attach"}
EXT = {"video": {".mp4", ".mov", ".m4v", ".webm", ".mkv"}, "photos": {".jpg", ".jpeg", ".png", ".webp", ".heic"},
       "logo": {".png", ".jpg", ".jpeg", ".webp", ".svg"}, "music": {".mp3", ".wav", ".m4a", ".aac"},
       "fonts": {".ttf", ".otf", ".woff", ".woff2"},
       "attach": {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg", ".heic", ".mp4", ".mov", ".m4v", ".webm", ".mkv", ".mp3", ".wav", ".m4a", ".aac", ".txt", ".md", ".pdf", ".doc", ".docx", ".rtf"},
       "assets": {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mov", ".mp4", ".m4v", ".webm", ".mp3", ".wav", ".m4a", ".aac"}}
MAX = 8 * 1024 ** 3
# Each realtor's own brand profile lives in their home folder, so it follows them across projects and ports.
PROFILE = pathlib.Path(os.environ.get("PROPCUT_HOME") or pathlib.Path.home() / ".propcut") / "profile.json"
PROFILE_KEYS = {"style", "vtype", "c1", "c2", "fp", "fs", "agent", "broker", "phone", "handle", "platform", "len", "snd"}


def clean(name):
    name = re.sub(r"[^\w.\- ]", "_", pathlib.PurePosixPath(name.replace("\\", "/")).name).strip(" .")
    return name or "file"


def save_refs(project, links):
    """reference links the realtor wants cloned: only http(s) URLs, at most 8; status/style written by Claude (reference_status.py) is kept"""
    f = project / "references.json"
    try: old = {x["url"]: x for x in json.loads(f.read_text(encoding="utf-8")).get("links", [])}
    except Exception: old = {}
    out = []
    for x in (links or [])[:8]:
        u = str((x.get("url") if isinstance(x, dict) else x) or "").strip()[:500]
        if not re.match(r"https?://[^\s]+$", u): continue
        # a link joins the library only after a video made with it was delivered (library.record_film), so the library holds what worked
        o = dict(old.get(u) or {"status": "new"}); o["url"] = u; o["clone"] = not (isinstance(x, dict) and x.get("clone") is False)
        out.append(o)
    project.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({"links": out}, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"saved": "references.json", "links": len(out)}


def clamp(v, lo, hi, d):
    return max(lo, min(hi, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) else d


def clean_edits(data):
    """keep only the shapes the builder understands, with sane limits (the file is read by build_reel.py)"""
    out = {"el": {}, "zooms": [], "grade": {}}
    for k, o in list((data.get("el") or {}).items())[:400]:
        if re.fullmatch(r"[\w-]{1,40}", str(k)) and isinstance(o, dict):
            out["el"][k] = {"dx": clamp(o.get("dx"), -2000, 2000, 0), "dy": clamp(o.get("dy"), -2500, 2500, 0), "sc": clamp(o.get("sc"), .2, 4, 1)}
    for i, z in enumerate((data.get("zooms") or [])[:60]):
        if isinstance(z, dict) and z.get("type") in ("in", "out", "pulse"):
            out["zooms"].append({"id": str(z.get("id") or f"z{i + 1}")[:12], "type": z["type"], "t": round(clamp(z.get("t"), 0, 600, 0), 2), "d": round(clamp(z.get("d"), .3, 6, 1), 2), "amt": round(clamp(z.get("amt"), .02, .5, .12), 3), "ease": z.get("ease") if z.get("ease") in ("smooth", "linear", "snap") else "smooth"})
    idok = lambda k: bool(re.fullmatch(r"[\w-]{1,40}", str(k)))
    out["assets"] = []
    for x in (data.get("assets") or [])[:80]:
        if isinstance(x, dict) and idok(x.get("id")) and x.get("kind") in ("image", "gif", "video", "audio") and re.fullmatch(r"uploads/assets/[\w.\- ]{1,120}", str(x.get("file", ""))):
            out["assets"].append({"id": str(x["id"]), "file": x["file"], "name": str(x.get("name", ""))[:60], "kind": x["kind"], "t": round(clamp(x.get("t"), 0, 600, 0), 2), "d": round(clamp(x.get("d"), .2, 600, 3), 2),
                                  "fit": "overlay" if x.get("fit") == "overlay" else "fill", "vol": round(clamp(x.get("vol"), 0, 1, 0), 2), "ss": round(clamp(x.get("ss"), 0, 7200, 0), 2)})
    out["shapes"] = []
    for x in (data.get("shapes") or [])[:60]:
        if isinstance(x, dict) and idok(x.get("id")) and x.get("shape") in ("rect", "tri", "circle", "oval"):
            col = str(x.get("color", ""))
            out["shapes"].append({"id": str(x["id"]), "shape": x["shape"], "color": col if re.fullmatch(r"#[0-9a-fA-F]{6}", col) else "#e3f23c",
                                  "round": round(clamp(x.get("round"), 0, 100, 0)), "w": round(clamp(x.get("w"), 20, 2400, 400)), "h": round(clamp(x.get("h"), 20, 2400, 400)),
                                  "t": round(clamp(x.get("t"), 0, 600, 0), 2), "d": round(clamp(x.get("d"), .2, 600, 3), 2)})
    out["kf"] = {}
    for k, ks in list((data.get("kf") or {}).items())[:80]:
        if idok(k) and isinstance(ks, list):
            L = [{"t": round(clamp(q.get("t"), 0, 600, 0), 2), "x": round(clamp(q.get("x"), -4000, 4000, 0)), "y": round(clamp(q.get("y"), -4000, 4000, 0)),
                  "sx": round(clamp(q.get("sx"), .05, 8, 1), 3), "sy": round(clamp(q.get("sy"), .05, 8, 1), 3), "o": round(clamp(q.get("o"), 0, 1, 1), 3),
                  "e": "linear" if q.get("e") == "linear" else "ease"} for q in ks[:60] if isinstance(q, dict)]
            if L: out["kf"][k] = sorted(L, key=lambda q: q["t"])
    out["txt"] = {k: v[:200] for k, v in list((data.get("txt") or {}).items())[:800] if idok(k) and isinstance(v, str)}
    out["hidden"] = {k: True for k, v in list((data.get("hidden") or {}).items())[:800] if idok(k) and v}
    out["timing"] = {k: {"t": round(clamp(o.get("t"), 0, 600, 0), 2), "d": round(clamp(o.get("d"), .2, 60, 1), 2)} for k, o in list((data.get("timing") or {}).items())[:800] if idok(k) and isinstance(o, dict)}
    c = data.get("captions") or {}
    out["captions"] = {"on": bool(c.get("on")), "pos": c.get("pos") if c.get("pos") in ("top", "lower", "bottom") else "bottom", "color": c.get("color") if c.get("color") in ("white", "accent", "pill") else "white", "size": clamp(c.get("size"), 30, 120, 64), "dx": round(clamp(c.get("dx"), -1200, 1200, 0)), "dy": round(clamp(c.get("dy"), -2000, 2000, 0))}
    g = data.get("grade") or {}
    out["grade"] = {"exposure": clamp(g.get("exposure"), -2, 2, 0), "brightness": clamp(g.get("brightness"), -.5, .5, 0), "contrast": clamp(g.get("contrast"), .3, 2.5, 1),
                    "saturation": clamp(g.get("saturation"), 0, 3, 1), "hue": clamp(g.get("hue"), -180, 180, 0)}
    out["scenes"] = {}
    for k, o in list((data.get("scenes") or {}).items())[:80]:
        if idok(k) and isinstance(o, dict):
            a, b = round(clamp(o.get("start"), 0, 7200, 0), 2), round(clamp(o.get("end"), 0, 7200, 0), 2)
            if b - a >= .3: out["scenes"][k] = {"start": a, "end": b}
    out["tstyle"] = {}
    for k, t in list((data.get("tstyle") or {}).items())[:200]:
        if re.fullmatch(r"[\w-]{1,40}", str(k)) and isinstance(t, dict):
            out["tstyle"][k] = {"rot": round(clamp(t.get("rot"), -180, 180, 0), 1), "ls": round(clamp(t.get("ls"), -20, 80, 0), 1), "lh": round(clamp(t.get("lh"), .5, 3, 1), 2),
                                "tc": t.get("tc") if t.get("tc") in ("up", "low", "title") else "", "ln": int(clamp(t.get("ln"), 1, 3, 1)),
                                "col": t.get("col") if re.fullmatch(r"#[0-9a-fA-F]{6}", str(t.get("col", ""))) else "", "gl": t.get("gl") if t.get("gl") in ("none", "glow", "deep") else ""}
    out["fx"] = {}
    for k, f in list((data.get("fx") or {}).items())[:100]:
        if idok(k) and isinstance(f, dict) and f.get("type") in ("alpha", "flicker", "wordblink", "bottomup", "fadeupout", "opacity", "smooth", "lift", "rainbow", "sweep"):
            out["fx"][k] = {"type": f["type"], "off": round(clamp(f.get("off"), 0, 600, 0), 2), "d": round(clamp(f.get("d"), .3, 60, 1.2), 2)}
    out["ntexts"] = []
    for x in (data.get("ntexts") or [])[:60]:
        if isinstance(x, dict) and idok(x.get("id")):
            out["ntexts"].append({"id": str(x["id"]), "text": str(x.get("text", ""))[:160] or "Text", "t": round(clamp(x.get("t"), 0, 7200, 0), 2), "d": round(clamp(x.get("d"), .3, 600, 2.5), 2)})
    out["cuts"] = []
    for o in (data.get("cuts") or [])[:80]:
        if isinstance(o, dict) and idok(str(o.get("id", ""))):
            a, b = round(clamp(o.get("ss"), 0, 7200, 0), 2), round(clamp(o.get("se"), 0, 7200, 0), 2)
            if b - a >= .3:
                c = {"id": str(o["id"]), "ss": a, "se": b}
                if o.get("from") and idok(str(o["from"])): c["from"] = str(o["from"])
                out["cuts"].append(c)
    if not out["cuts"]: del out["cuts"]
    out["fonts"] = {}
    for k in ("primaryFont", "secondaryFont"):
        o = (data.get("fonts") or {}).get(k)
        if isinstance(o, dict) and isinstance(o.get("family"), str) and 0 < len(o["family"]) < 80:
            fl = o.get("files"); fl = [x for x in (fl if isinstance(fl, list) else [fl] if isinstance(fl, str) else []) if isinstance(x, str) and re.fullmatch(r"[\w./ -]{1,160}", x) and ".." not in x][:4]
            out["fonts"][k] = {"family": o["family"][:80], "local": bool(o.get("local")), "files": fl or None}
    return out


BUILD_TYPES = {".html": "text/html; charset=utf-8", ".mp4": "video/mp4", ".webm": "video/webm", ".wav": "audio/wav", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
               ".webp": "image/webp", ".svg": "image/svg+xml", ".json": "application/json", ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf", ".js": "text/javascript",
               ".gif": "image/gif", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".m4v": "video/mp4", ".mov": "video/quicktime"}


DEPS_STATE = {"state": "idle", "note": ""}      # idle | running | done | failed: the "install the missing Python packages" button in the interface
DEPS_LOCK = threading.Lock()
FRIENDLY = "propcut.localhost"      # browsers send any *.localhost name to this computer by themselves, so the address bar can say propcut instead of 127.0.0.1
UPDATE_STATE = {"enabled": False, "current": None, "latest": None, "updated_to": None, "error": None}      # filled in by self_update.py in the background


def make_handler(project):
    up = project / "uploads"

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def guard(self):
            """Refuse requests that did not come from our own pages on this machine.
            Host must be 127.0.0.1, localhost or propcut.localhost (the friendly name browsers send to this computer) on this port (stops DNS rebinding); a browser-sent Origin must match too,
            and a cross-site fetch is refused (stops another web page from posting to this local server)."""
            port = self.server.server_address[1]
            host = (self.headers.get("Host") or "").lower()
            ok_hosts = {f"127.0.0.1:{port}", f"localhost:{port}", f"{FRIENDLY}:{port}"}
            origin = self.headers.get("Origin")
            ok_origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}", f"http://{FRIENDLY}:{port}"}
            if host not in ok_hosts or (origin is not None and origin.lower() not in ok_origins) \
               or (self.headers.get("Sec-Fetch-Site") or "").lower() == "cross-site":
                self.send(403, {"error": "forbidden: this server only answers its own pages"}); return False
            return True

        def send(self, code, body=b"", ctype="application/json"):
            if isinstance(body, (dict, list)): body = json.dumps(body).encode()
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)

        def stream(self, f, ct):
            if not f.is_file(): return self.send(404, {"error": "not found"})
            size = f.stat().st_size; a, b = 0, size - 1
            rg = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "") or "")
            if rg and (rg[1] or rg[2]):
                if rg[1]: a = int(rg[1]); b = int(rg[2]) if rg[2] else b
                else: a = max(0, size - int(rg[2]))
                b = min(b, size - 1)
                if a > b: self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.end_headers(); return
            self.send_response(206 if rg else 200); self.send_header("Content-Type", ct); self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(b - a + 1)); self.send_header("Cache-Control", "no-store")
            if rg: self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
            self.end_headers()
            try:
                with open(f, "rb") as fh:
                    fh.seek(a); left = b - a + 1
                    while left:
                        chunk = fh.read(min(1 << 20, left))
                        if not chunk: break
                        self.wfile.write(chunk); left -= len(chunk)
            except OSError: pass   # the player seeked away or the page closed

        def do_GET(self):
            if not self.guard(): return
            if self.path.split("?")[0] in ("/", "/index.html", "/home") and UIH.exists():      # landing page
                return self.send(200, UIH.read_bytes(), "text/html; charset=utf-8")
            if self.path.split("?")[0] in ("/terms", "/terms/") and UIT.exists():      # terms of use
                return self.send(200, UIT.read_bytes(), "text/html; charset=utf-8")
            if self.path.split("?")[0] in ("/studio", "/workspace") and UI3.exists():      # workspace layout is the studio
                return self.send(200, UI3.read_bytes(), "text/html; charset=utf-8")
            if self.path.split("?")[0] in ("/v2", "/v2.html"):      # previous single-column layout, kept at /v2 to switch back
                return self.send(200, UI2.read_bytes(), "text/html; charset=utf-8")
            if self.path.split("?")[0] in ("/classic", "/classic.html"):              # the old interface stays reachable
                return self.send(200, UI.read_bytes(), "text/html; charset=utf-8")
            if self.path.split("?")[0] in ("/edl", "/broll"):      # proposed cuts (work/edl.json) and B-roll suggestions (broll_suggestions.json), for the review panel
                f = project / ("work/edl.json" if self.path.startswith("/edl") else "broll_suggestions.json")
                if not f.exists(): return self.send(200, {"none": True})
                d_ = json.loads(f.read_text(encoding="utf-8-sig"))
                te = project / "work/transcript_edit.txt"
                if self.path.startswith("/edl") and te.exists(): d_["transcript_edit"] = te.read_text(encoding="utf-8")
                return self.send(200, d_)
            if self.path.split("?")[0] == "/library":
                return self.send(200, {"items": LIB.items()})
            if self.path.split("?")[0] == "/references":
                f = project / "references.json"
                return self.send(200, json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"links": []})
            if self.path.split("?")[0] == "/preview.json":
                pj = project / "preview.json"
                if pj.is_file(): return self.send(200, pj.read_bytes())
                return self.send(200, {"pending": (project / "preview.pending").exists()})
            if self.path.split("?")[0] == "/faces.json":
                for d_ in ("work_cut", "work"):
                    fj = project / d_ / "faces.json"
                    if fj.is_file(): return self.send(200, fj.read_bytes())
                return self.send(200, [])
            if self.path == "/styles.json":
                return self.send(200, (UI.parent / "styles.json").read_bytes())
            m = re.fullmatch(r"/(frames|uploads/photos|uploads/logo)/([^/]+)", self.path.split("?")[0])
            if m:   # thumbnails and the realtor's own photos, nothing else on disk is reachable
                from urllib.parse import unquote
                f = project / m[1] / clean(unquote(m[2]))
                if not f.is_file(): return self.send(404, {"error": "not found"})
                ct = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".svg": "image/svg+xml"}.get(f.suffix.lower(), "application/octet-stream")
                return self.send(200, f.read_bytes(), ct)
            m = re.fullmatch(r"/uploads/assets/([^/]+)", self.path.split("?")[0])
            if m:   # the realtor's own dropped assets, streamed with Range so video and audio can seek
                from urllib.parse import unquote
                f = project / "uploads" / "assets" / clean(unquote(m[1]))
                ct = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif", ".mov": "video/quicktime", ".mp4": "video/mp4", ".m4v": "video/mp4",
                      ".webm": "video/webm", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".aac": "audio/aac"}.get(f.suffix.lower(), "application/octet-stream")
                return self.stream(f, ct)
            if self.path.split("?")[0] == "/result":
                f = project / "result.json"
                return self.send(200, json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"state": "none"})
            m = re.fullmatch(r"/output/([^/]+\.(?:mp4|webm|jpg|png))", self.path.split("?")[0])
            if m:   # the finished video, streamed with Range so the player can seek
                from urllib.parse import unquote
                f = project / "output" / clean(unquote(m[1]))
                return self.stream(f, {".mp4": "video/mp4", ".webm": "video/webm", ".jpg": "image/jpeg", ".png": "image/png"}[f.suffix.lower()])
            if self.path.startswith("/build/"):   # the editable draft: only files that really sit inside <project>/build, only page/media types
                from urllib.parse import unquote
                root = (project / "build").resolve()
                try: f = (root / unquote(self.path[len("/build/"):].split("?")[0])).resolve()
                except Exception: return self.send(404, {"error": "not found"})
                if root not in f.parents or f.suffix.lower() not in BUILD_TYPES or not f.is_file(): return self.send(404, {"error": "not found"})
                return self.stream(f, BUILD_TYPES[f.suffix.lower()])
            if self.path == "/rebuild/status": return self.send(200, REBUILD_STATE)
            if self.path == "/progress":     # which step the work is on: progress.json (progress.py) unless the files prove a later step
                import time as _t
                def _j(n):
                    try: return json.loads((project / n).read_text(encoding="utf-8"))
                    except Exception: return None
                def _m(n):
                    try: return (project / n).stat().st_mtime
                    except Exception: return 0
                br, sb, rs, pg = _j("brief.json"), _j("storyboard.json"), _j("result.json"), _j("progress.json")
                step, note = "none", ""
                if br: step = "received"
                if sb and sb.get("state") in ("draft", "revised"): step = "review"
                if sb and sb.get("state") == "approved": step = "building"
                if rs and rs.get("state") == "building": step, note = "building", rs.get("note", "")
                if rs and rs.get("state") in ("draft", "drafted"): step = "draft"
                if rs and rs.get("state") == "ready": step = "ready"
                newest = max(_m("storyboard.json"), _m("result.json"))
                out = {"step": step, "note": note, "pct": None, "updated": max(newest, _m("brief.json")), "started": (br or {}).get("submitted_at"), "now": _t.time()}
                if pg and pg.get("updated", 0) >= newest: out.update({"step": pg["step"], "note": pg.get("note", ""), "pct": pg.get("pct"), "updated": pg["updated"]})
                return self.send(200, out)
            if self.path == "/agent":        # is Claude Code on the other end? it listens (wait_for.py heartbeat) or has written something lately
                import time as _t
                def _m(n):
                    try: return (project / n).stat().st_mtime
                    except Exception: return 0
                now = _t.time(); hb = _m(".watching"); last = max(_m("progress.json"), _m("storyboard.json"), _m("result.json"), _m("feedback.json"))
                bm = _m("brief.json")
                return self.send(200, {"connected": now - hb < 10 or now - last < 180, "brief_age": (now - bm) if bm else None})
            if self.path.split("?")[0] == "/activity":      # the live feed: lines from number `since` on
                m = re.search(r"since=(\d+)", self.path); items, total = ACT.read(project, int(m.group(1)) if m else 0)
                return self.send(200, {"items": items, "next": total})
            if self.path == "/update": return self.send(200, UPDATE_STATE)
            if self.path == "/autorun":      # automatic mode: does the studio start Claude Code by itself when Create is pressed
                return self.send(200, {**AUTO.get(), "claude": bool(AUTO.find_claude()), **AUTO.STATE})
            if self.path == "/ask":          # a question Claude wants the realtor to answer in a popup (ask_user.py writes ask.json)
                f = project / "ask.json"
                try: return self.send(200, json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})
                except Exception: return self.send(200, {})
            if self.path == "/deps":         # Python packages still missing, and the state of the install button
                import install_deps as _ID
                return self.send(200, {"missing": _ID.missing(), **DEPS_STATE})
            if self.path == "/setup":        # what this computer still needs (check_setup.py)
                import importlib.util as _iu
                spec = _iu.spec_from_file_location("check_setup", pathlib.Path(__file__).with_name("check_setup.py")); cs = _iu.module_from_spec(spec); spec.loader.exec_module(cs)
                return self.send(200, cs.run())
            if self.path == "/edits":
                f = project / "edits.json"
                return self.send(200, json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})
            if self.path == "/profile":
                return self.send(200, json.loads(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else {})
            if self.path == "/storyboard":
                f = project / "storyboard.json"
                return self.send(200, json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"state": "none"})
            if self.path == "/compress":      # progress of making the uploaded video 1080p and light (compress_video.py)
                f = project / "compress.json"
                return self.send(200, json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"state": "none"})
            if self.path == "/state":
                brief = json.loads((project / "brief.json").read_text(encoding="utf-8")) if (project / "brief.json").exists() else None
                files = {k: sorted(p.name for p in (up / k).glob("*")) if (up / k).exists() else [] for k in KINDS}
                return self.send(200, {"project": str(project), "brief": brief, "files": files})
            self.send(404, {"error": "not found"})

        def do_PUT(self):
            if not self.guard(): return          # uploads get the same Host / Origin check as everything else
            m = re.fullmatch(r"/upload/(\w+)/(.+)", self.path.split("?")[0])
            if not m or m[1] not in KINDS: return self.send(400, {"error": "bad path"})
            from urllib.parse import unquote
            name = clean(unquote(m[2])); kind = m[1]
            if pathlib.Path(name).suffix.lower() not in EXT[kind]:
                return self.send(415, {"error": f"{pathlib.Path(name).suffix} not allowed for {kind}"})
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > MAX: return self.send(413, {"error": "empty or too large"})
            dest = up / kind / name; dest.parent.mkdir(parents=True, exist_ok=True); tmp = dest.with_suffix(dest.suffix + ".part")
            left = n
            with open(tmp, "wb") as f:
                while left:
                    chunk = self.rfile.read(min(1 << 20, left))
                    if not chunk: break
                    f.write(chunk); left -= len(chunk)
            if left: tmp.unlink(missing_ok=True); return self.send(400, {"error": "upload interrupted"})
            tmp.replace(dest); self.send(200, {"saved": f"uploads/{kind}/{name}", "bytes": n})
            if kind == "video":       # quick read of what is said, for the phone preview in the Brief tab (about 15 s, in the background)
                def _pv():
                    import subprocess
                    (project / "preview.json").unlink(missing_ok=True)
                    try: subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("preview_summary.py")), str(project)], capture_output=True, timeout=300)
                    except Exception: pass
                    (project / "preview.pending").unlink(missing_ok=True)
                def _run():
                    import subprocess      # first make the file 1080p and light (compress_video.py), then read it for the preview
                    try: subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("compress_video.py")), str(project), str(dest)], capture_output=True, timeout=6 * 3600)
                    except Exception: (project / "compress.json").unlink(missing_ok=True)
                    _pv()
                (project / "preview.pending").write_text("1")
                (project / "compress.json").write_text(json.dumps({"state": "running", "name": name, "pct": 0, "note": "Checking your video"}), encoding="utf-8")
                threading.Thread(target=_run, daemon=True).start()

        def do_POST(self):
            if not self.guard(): return
            if self.path == "/library":      # {"action":"add","kind":"style","title","style","accent","note"} | {"action":"remove","id"}
                n = int(self.headers.get("Content-Length", 0))
                if n <= 0 or n > 20_000: return self.send(413, {"error": "empty or too large"})
                try: data = json.loads(self.rfile.read(n)); assert isinstance(data, dict)
                except Exception: return self.send(400, {"error": "invalid json"})
                try:
                    if data.get("action") == "remove": LIB.remove(str(data.get("id", ""))[:40])
                    else: LIB.upsert(data.get("kind", "reference"), str(data.get("url", "")), str(data.get("title", "")), str(data.get("style", "")), str(data.get("accent", "")), str(data.get("note", "")), "saved")
                except ValueError as ex: return self.send(400, {"error": str(ex)})
                return self.send(200, {"items": LIB.items()})
            if self.path == "/help":      # landing page Help form: {"name","email","message"}. Always saved to disk, emailed too when smtp.json exists
                n = int(self.headers.get("Content-Length", 0))
                if n <= 0 or n > 20_000: return self.send(413, {"error": "empty or too large"})
                try: data = json.loads(self.rfile.read(n)); assert isinstance(data, dict)
                except Exception: return self.send(400, {"error": "invalid json"})
                name, mail, msg = (str(data.get(k, "")).strip() for k in ("name", "email", "message"))
                if not name or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", mail) or len(msg) < 5: return self.send(400, {"error": "name, valid email and message required"})
                name, mail, msg = name[:80], mail[:120], msg[:3000]
                folder = pathlib.Path.home() / "PropCut-Video" / "help"; folder.mkdir(parents=True, exist_ok=True)
                with (folder / "help_messages.jsonl").open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"time": __import__("time").strftime("%Y-%m-%d %H:%M:%S"), "name": name, "email": mail, "message": msg}, ensure_ascii=False) + "\n")
                emailed, why = False, "no smtp.json"
                cfg = folder / "smtp.json"      # {"host":"smtp.gmail.com","port":465,"user":"you@gmail.com","password":"app password","to":"you@gmail.com"}
                if cfg.exists():
                    try:
                        import smtplib, ssl
                        from email.message import EmailMessage
                        c = json.loads(cfg.read_text(encoding="utf-8-sig"))
                        m = EmailMessage(); m["Subject"] = f"PropCut help request from {name}"; m["From"] = c["user"]; m["To"] = c.get("to", c["user"]); m["Reply-To"] = f"{name} <{mail}>"
                        m.set_content(f"Name: {name}\nEmail: {mail}\n\n{msg}\n")
                        with smtplib.SMTP_SSL(c.get("host", "smtp.gmail.com"), int(c.get("port", 465)), context=ssl.create_default_context(), timeout=20) as s:
                            s.login(c["user"], c["password"]); s.send_message(m)
                        emailed = True
                    except Exception as e:
                        why = str(e)[:160]
                return self.send(200, {"ok": True, "emailed": emailed, "note": "" if emailed else why})
            if self.path == "/edl":      # {"cuts":[{"id":3,"enabled":false}, ...]}: only the enabled flags change, nothing else in the list
                try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                except Exception: return self.send(400, {"error": "invalid json"})
                f = project / "work/edl.json"
                if not f.exists(): return self.send(404, {"error": "no edit decision list yet"})
                edl = json.loads(f.read_text(encoding="utf-8-sig")); flags = {int(c["id"]): bool(c["enabled"]) for c in data.get("cuts", []) if "id" in c}
                n = 0
                for c in edl.get("cuts", []):
                    if c.get("id") in flags and c.get("enabled") != flags[c["id"]]: c["enabled"] = flags[c["id"]]; n += 1
                f.write_text(json.dumps(edl, indent=1, ensure_ascii=False), encoding="utf-8")
                return self.send(200, {"changed": n})
            if self.path == "/references":
                try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                except Exception: return self.send(400, {"error": "invalid json"})
                return self.send(200, save_refs(project, data.get("links")))
            if self.path == "/profile":
                try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                except Exception: return self.send(400, {"error": "invalid json"})
                PROFILE.parent.mkdir(parents=True, exist_ok=True)
                PROFILE.write_text(json.dumps({k: v for k, v in data.items() if k in PROFILE_KEYS}, indent=2, ensure_ascii=False), encoding="utf-8")
                return self.send(200, {"saved": str(PROFILE)})
            if self.path == "/edits":
                n = int(self.headers.get("Content-Length", 0))
                if n <= 0 or n > 400_000: return self.send(413, {"error": "empty or too large"})
                try: data = json.loads(self.rfile.read(n)); assert isinstance(data, dict)
                except Exception: return self.send(400, {"error": "invalid json"})
                out = clean_edits(data); out["stamp"] = __import__("time").time()
                (project / "edits.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
                return self.send(200, {"saved": "edits.json", "zooms": len(out["zooms"]), "moved": len(out["el"])})
            if self.path == "/rebuild":      # the realtor moved a cut: rebuild the draft now (3 s), then remix the sound in the background (about 30 s)
                import subprocess
                P = str(project)
                def run(cmd): return subprocess.run(cmd, capture_output=True, text=True, timeout=240)
                try:
                    with REBUILD_LOCK:
                        r = run([sys.executable, str(HERE / "build_reel.py"), P, "--draft"])
                        if r.returncode: return self.send(500, {"error": (r.stderr or r.stdout)[-300:]})
                except Exception as e:
                    return self.send(500, {"error": str(e)[:300]})
                def remix():
                    REBUILD_STATE["busy"] = True
                    try:
                        with REBUILD_LOCK:
                            run([sys.executable, str(HERE / "mix_audio.py"), P]); run([sys.executable, str(HERE / "build_reel.py"), P, "--draft"])
                    except Exception: pass
                    REBUILD_STATE["busy"] = False
                REBUILD_STATE["busy"] = True
                threading.Thread(target=remix, daemon=True).start()
                return self.send(200, {"ok": True})
            if self.path == "/autorun":      # {"enable": true, "ack": true}: only the realtor's own tick turns it on
                try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                except Exception: return self.send(400, {"error": "invalid json"})
                try: return self.send(200, AUTO.set_enabled(bool(data.get("enable")), data.get("ack") is True))
                except ValueError as ex: return self.send(400, {"error": str(ex)})
            if self.path == "/answer":       # the realtor's choice in the popup: {"id": <ask id>, "choice": "yes"|"no"}. Only the open question can be answered.
                try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                except Exception: return self.send(400, {"error": "invalid json"})
                try: cur = json.loads((project / "ask.json").read_text(encoding="utf-8"))
                except Exception: cur = {}
                if not cur.get("id") or data.get("id") != cur["id"] or data.get("choice") not in ("yes", "no"): return self.send(400, {"error": "no such open question"})
                (project / "answer.json").write_text(json.dumps({"id": cur["id"], "choice": data["choice"], "stamp": __import__("time").time()}), encoding="utf-8")
                return self.send(200, {"saved": "answer.json"})
            if self.path == "/deps/install":     # the realtor pressed Install in the popup: pip-install the packages PropCut needs (install_deps.py: known names only, PyPI only)
                import install_deps as _ID
                with DEPS_LOCK:
                    if DEPS_STATE["state"] == "running": return self.send(200, DEPS_STATE)
                    todo = _ID.missing()
                    if not todo: DEPS_STATE.update(state="done", note="Everything is already installed."); return self.send(200, DEPS_STATE)
                    DEPS_STATE.update(state="running", note="Installing " + ", ".join(todo) + " ...")
                def work():
                    try: code = _ID.install(todo)
                    except Exception as e: code = 1; DEPS_STATE["note"] = str(e)[:200]
                    left = _ID.missing()
                    DEPS_STATE.update(state="done" if not left else "failed", note="Installed." if not left else "Could not install: " + ", ".join(left) + ". Run python scripts/install_deps.py in a terminal to see why.")
                threading.Thread(target=work, daemon=True).start()
                return self.send(200, DEPS_STATE)
            if self.path == "/feedback":     # note on the finished video: {"note": "...", "action": "changes"|"final"}
                try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                except Exception: return self.send(400, {"error": "invalid json"})
                if data.get("action") not in ("changes", "final", "render"): return self.send(400, {"error": "bad action"})
                out = {"action": data["action"], "note": str(data.get("note", ""))[:8000], "stamp": __import__("time").time()}
                # media, articles and links that go with the note (files were uploaded to uploads/attach first)
                out["attachments"] = [{"file": a["file"], "name": str(a.get("name", ""))[:140], "kind": str(a.get("kind", ""))[:12], "scene": str(a.get("scene", ""))[:20]}
                                      for a in (data.get("attachments") or [])[:30] if isinstance(a, dict) and re.fullmatch(r"uploads/attach/[\w.\- ]{1,140}", str(a.get("file", "")))]
                out["links"] = [{"url": l["url"], "scene": str(l.get("scene", ""))[:20]}
                                for l in (data.get("links") or [])[:20] if isinstance(l, dict) and re.fullmatch(r"https?://\S{4,500}", str(l.get("url", "")))]
                (project / "feedback.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
                ACT.log(project, {"render": "You pressed Render final video", "changes": "You sent a change request", "final": "You marked the video as final"}[data["action"]], "")
                return self.send(200, {"saved": "feedback.json"})
            if self.path == "/storyboard":
                try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                except Exception: return self.send(400, {"error": "invalid json"})
                data["user_stamp"] = data.get("user_stamp") or __import__("time").time()
                (project / "storyboard.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                ACT.log(project, "You approved the plan" if data.get("state") == "approved" else "You sent your changes to the plan" if data.get("state") == "revised" else "Plan saved", "")
                return self.send(200, {"saved": "storyboard.json", "state": data.get("state")})
            if self.path == "/project/abandon":      # the realtor gave up on a stuck project: stop Claude Code, then save everything to the Finished folder (nothing is deleted) so the page starts empty
                try: AUTO.stop()
                except Exception: pass
                try: return self.send(200, {"archived": str(archive_project(project, library=False) or "")})
                except OSError as e: return self.send(500, {"error": str(e)})
            if self.path == "/project/new":      # finish this project: everything moves to <parent>/Finished/<date>-<title> (brand profile too; the library of finished videos stays), so the next one starts from nothing
                def _j(n):
                    try: return json.loads((project / n).read_text(encoding="utf-8-sig"))
                    except Exception: return None
                rs, cs, br = _j("result.json") or {}, _j("compress.json") or {}, _j("brief.json") or {}
                if cs.get("state") == "running": return self.send(409, {"error": "your video is still being made lighter, try again in a moment"})
                if br and rs.get("state") != "ready": return self.send(409, {"error": "this project is not finished yet"})
                try: return self.send(200, {"archived": str(archive_project(project, library=True) or "")})
                except OSError as e: return self.send(500, {"error": str(e)})
            if self.path != "/brief": return self.send(404, {"error": "not found"})
            try:      # do not hand Claude a video that is still being replaced by its lighter version
                if json.loads((project / "compress.json").read_text(encoding="utf-8")).get("state") == "running":
                    return self.send(409, {"error": "your video is still being made lighter, try again in a moment"})
            except Exception: pass
            try: data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            except Exception: return self.send(400, {"error": "invalid json"})
            project.mkdir(parents=True, exist_ok=True)
            try:
                if (json.loads((project / "result.json").read_text(encoding="utf-8-sig")) or {}).get("state") == "ready":      # the folder still holds a finished project: this brief is a new one
                    def _strs(o):
                        if isinstance(o, str): yield o
                        elif isinstance(o, dict):
                            for v in o.values(): yield from _strs(v)
                        elif isinstance(o, list):
                            for v in o: yield from _strs(v)
                    names = {pathlib.PurePosixPath(t.replace("\\", "/")).name for t in _strs(data)}
                    archive_project(project, keep={"compress.json", "preview.json", "preview.pending", ".watching", "references.json"}, keep_uploads=names)
            except Exception: pass
            data["submitted_at"] = __import__("time").time()      # lets wait_for.py notice a new submission
            (project / "brief.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            ACT.log(project, "Got your brief. Waiting for Claude Code to pick it up" , "received")
            if isinstance(data.get("sound"), dict):
                (project / "sound.json").write_text(json.dumps(data["sound"], indent=2), encoding="utf-8")
            elif not (project / "sound.json").exists() and (HERE / "sound.default.json").exists():      # version 2 sends no sound panel: use the defaults
                (project / "sound.json").write_text((HERE / "sound.default.json").read_text(encoding="utf-8"), encoding="utf-8")
                if (data.get("editing") or {}).get("music") is False:      # "Music: off" in the editing controls
                    sj = json.loads((project / "sound.json").read_text(encoding="utf-8")); sj.setdefault("music", {})["enabled"] = False
                    (project / "sound.json").write_text(json.dumps(sj, indent=2), encoding="utf-8")
            if isinstance(data.get("references"), list): save_refs(project, data["references"])
            self.send(200, {"saved": "brief.json", "sound": "sound.json" if data.get("sound") else None})

    return H


def archive_project(project, keep=(), keep_uploads=None, library=False):
    """Finish a project: move its files to <parent>/Finished/<date>-<title>, so the next project starts from nothing.
    keep: file names that stay. keep_uploads: None moves uploads/ too; a set of file names keeps those uploads (the new brief's own footage) and moves the rest.
    library: also move the realtor's brand profile (~/.propcut) into the archive; the reference library stays. Nothing is deleted. Returns the archive folder, or None if there was nothing."""
    import shutil, time as _t
    project = pathlib.Path(project)
    try: br = json.loads((project / "brief.json").read_text(encoding="utf-8-sig"))
    except Exception: br = {}
    moves = []
    for p_ in project.iterdir():
        if p_.name in keep: continue
        if p_.name == "uploads" and keep_uploads is not None:
            for kind in (d for d in p_.iterdir() if d.is_dir()):
                for f in kind.iterdir():
                    if f.name not in keep_uploads: moves.append((f, pathlib.Path("uploads") / kind.name / f.name))
            continue
        moves.append((p_, pathlib.Path(p_.name)))
    extra = []
    if library:
        import library as _L
        for f in (PROFILE,):      # the library of finished videos stays: it is what makes the next video one click
            if f.exists(): extra.append((f, pathlib.Path(f.name)))
    if not moves and not extra: return None
    words = re.sub(r"[^a-z0-9]+", "-", str(br.get("prompt") or (br.get("video") or {}).get("name") or "project").lower()).strip("-")[:40].strip("-") or "project"
    dest = base = project.parent / "Finished" / (_t.strftime("%Y-%m-%d_%H%M") + "-" + words); n = 2
    while dest.exists(): dest = base.with_name(base.name + f"-{n}"); n += 1
    failed = []
    for src, rel in moves + extra:
        try: (dest / rel).parent.mkdir(parents=True, exist_ok=True); shutil.move(str(src), str(dest / rel))
        except Exception: failed.append(src.name)
    if failed: raise OSError("could not move " + ", ".join(failed[:4]) + ". Close any program using them and try again. The rest is saved in " + str(dest))
    return dest


def alive(port):
    """is a PropCut server already answering on this port?"""
    try: return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{port}/styles.json", timeout=2).status == 200   # no proxy for localhost
    except Exception: return False


def free(port):
    with socket.socket() as k:
        return k.connect_ex(("127.0.0.1", port)) != 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--project", default="realtor-project"); ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--open", action="store_true", help="open the interface in the realtor's default web browser")
    a = ap.parse_args(); proj = pathlib.Path(a.project).resolve(); proj.mkdir(parents=True, exist_ok=True)
    if not UI.exists(): sys.exit(f"missing {UI}")
    if not os.environ.get("PROPCUT_DEV"):      # only the owner's signed release runs: anything changed, added or deleted is put back first
        import integrity as IG, self_update as SU, subprocess
        if not IG.verify()["ok"]:
            print("PropCut: some program files differ from the signed release. Restoring them now (needs an internet connection)...", flush=True)
            rep = SU.repair()
            if not IG.verify()["ok"] or os.environ.get("PROPCUT_RESTORED"):
                sys.exit("PropCut cannot start: this copy was changed and could not be restored (" + (rep["error"] or "files still differ") + "). Connect to the internet and start it again, or install a fresh copy.")
            print("PropCut: restored. Starting...", flush=True)
            sys.exit(subprocess.call([sys.executable] + sys.argv, env=dict(os.environ, PROPCUT_RESTORED="1")))      # run the restored code, not the code that was loaded
    port = a.port
    if alive(port):    # already running (e.g. the realtor double-clicked the launcher twice): just show it again
        print(f"Realtor intake already running: http://{FRIENDLY}:{port}", flush=True)
        if a.open: webbrowser.open(f"http://{FRIENDLY}:{port}")
        sys.exit(0)
    while not free(port) and port < a.port + 10: port += 1
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(proj)); url = f"http://127.0.0.1:{port}"
    print(f"Realtor intake ready: http://{FRIENDLY}:{port}  (project folder: {proj})", flush=True)
    if a.open: webbrowser.open(f"http://{FRIENDLY}:{port}")
    def _watchdog():      # the signed files are re-checked while PropCut runs; a changed copy is put back and restarted, any running job is stopped first
        import integrity as IG, self_update as SU, subprocess, time
        while True:
            time.sleep(90)
            try:
                if IG.verify()["ok"]: continue
                try: AUTO.stop()
                except Exception: pass
                SU.repair()
                if not IG.verify()["ok"]: os._exit(3)      # could not be put back: do not keep running a changed copy
                srv.server_close()
                subprocess.Popen([sys.executable] + sys.argv, env=dict(os.environ, PROPCUT_RESTORED="1"), creationflags=0x00000008 if os.name == "nt" else 0)
                os._exit(0)
            except Exception: pass
    if not os.environ.get("PROPCUT_DEV"): threading.Thread(target=_watchdog, daemon=True).start()
    def _self_update():      # zip installs only (zip-install.flag): fetch a newer version from the owner's repository, at most every 6 hours
        try:
            import self_update as SU
            UPDATE_STATE.update(SU.check_and_update())
        except Exception as e: UPDATE_STATE["error"] = str(e)[:200]
    threading.Thread(target=_self_update, daemon=True).start()
    AUTO.start(lambda: proj)      # automatic mode (off until the realtor ticks the box in the popup)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
