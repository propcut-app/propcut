#!/usr/bin/env python3
"""Build a HyperFrames project from the realtor's APPROVED storyboard (storyboard.json) and brief (brief.json).

Usage: build_reel.py <project_folder> [--out <project>/build]
Reads  <project>/storyboard.json, brief.json, uploads/, and the prep outputs in <project>/work/:
       aroll_full.mp4 (1080x1920), faces.json, transcript.json [{text,start,end}], cutout_hook.webm (only if a hook word sits behind the speaker)
Writes <out>/index.html, <out>/sfx_events.json, <out>/assets/, <out>/build_report.json
Then run: mix_audio.py <out>, build_reel.py again (adds the sound bed), hyperframes check, render, post_result.py.

Two modes:
  --draft   the editable draft the realtor adjusts in the interface's Edit tab (nothing is rendered). Footage stays untouched; the colour
            look is previewed live. Build it into <project>/build.
  (default) the FINAL build: applies <project>/edits.json (moved/resized text and photos, zoom blocks, colour look). The colour look is
            baked into copies of the footage with ffmpeg (no CSS filters on footage in a render). Build it into <project>/build_final.
edits.json: {"shapes": [{"id","shape": rect|tri|circle|oval,"color","round": 0..100,"w","h","t","d"}],
             "kf": {"<element id>": [{"t","x","y","sx","sy","o","e": ease|linear}]}   (keyframes: position, horizontal/vertical scale, opacity),
             "assets": [{"id","file":"uploads/assets/<name>","name","kind": image|gif|video|audio,"t","d","fit": fill|overlay,"vol": 0..1}],
             "txt": {"<id>": "new wording"}, "timing": {"<id>": {"t","d"}}, "hidden": {"<id>": true},
             "captions": {"on": bool, "pos": top|lower|bottom, "color": white|accent|pill, "size": px, "dx": px, "dy": px (the whole caption block is dragged in the picture)},
             "el": {"<element id>": {"dx": px, "dy": px, "sc": 1.0}}, "zooms": [{"id","type": in|out|pulse,"t","d","amt"}],
             "grade": {"exposure": stops, "brightness": -0.3..0.3, "contrast": 1.0, "saturation": 1.0, "hue": degrees}}

What each scene becomes (storyboard `kind` + `media.source`):
  aroll                    speaker + type (hook behind the head if a cutout exists, keywords below the chin, never over the face)
  broll_split/card_split   visual on top half, speaker bottom half, caption pills on the visual
  broll_full/card_full/cta visual full screen, no speaker, pills (or the end card)
  media.source  aroll      plain speaker (a removed scene is also shown as plain speaker: the speech must keep playing)
                photo      the realtor's own photo from uploads/photos, animated (media.motion: kenburns|push|pan|float)
                stock      a video file: media.file, or the media.name of a clip logged in stock_log.json by fetch_broll.py. Missing = reported (the builder itself never downloads)
                image      any image Claude made or got: media.file (png/jpg/webp/svg) in generated/ or uploads/, media.fit cover|contain
                card       a designed graphic built here from media.spec (templates stat|list|compare|quote), or derived from the scene text
Exit code 2 and a MISSING list when a scene needs a file that is not there.
"""
import argparse, glob, hashlib, html, json, os, pathlib, re, shutil, subprocess, sys
import numpy as np
from fontTools.ttLib import TTFont

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--out"); ap.add_argument("--headtop", type=int, default=240); ap.add_argument("--overlap", type=int, default=18); ap.add_argument("--draft", action="store_true")
a = ap.parse_args()
P = pathlib.Path(a.project); OUT = pathlib.Path(a.out) if a.out else P / "build"; W = P / "work"; import activity; activity.log(P, "Building your editable draft" if a.draft else "Building the final video with your edits", "building")
rd = lambda p, d=None: json.loads(p.read_text(encoding="utf-8")) if p.exists() else d
SB = rd(P / "storyboard.json"); BR = rd(P / "brief.json", {}) or {}; ED = rd(P / "edits.json", {}) or {}
if not SB or not SB.get("scenes"): sys.exit("no storyboard.json with scenes in " + str(P))
if SB.get("state") != "approved": print("WARNING: storyboard state is", SB.get("state"), "(not approved yet)")
SCENES = SB["scenes"]; DUR = round(float(SB.get("duration") or SCENES[-1]["end"]), 2)
for _s in SCENES:      # the realtor moved a cut in the editor: edits.json "scenes": {id: {start, end}}
    _o = (ED.get("scenes") or {}).get(str(_s.get("id")))
    if isinstance(_o, dict) and "start" in _o and "end" in _o:
        _s["start"] = round(float(_o["start"]), 2); _s["end"] = round(float(_o["end"]), 2)

# ---- independent cuts: edits.json "cuts" = [{id, from?, ss, se}] in timeline order. Each cut plays source seconds ss..se of the raw video.
# The raw video is re-assembled into work_cut/ (aroll_full.mp4, transcript.json, faces.json) and everything below runs on that, unchanged.
def _probe_dur(p):
    try: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip())
    except Exception: return 0.0
SRC_DUR = _probe_dur(W / "aroll_full.mp4") if (W / "aroll_full.mp4").exists() else 0.0
_cuts = ED.get("cuts")
if isinstance(_cuts, list) and _cuts and SRC_DUR:
    _byid = {str(s.get("id")): s for s in SCENES}; _plan = []; _off = 0.0
    for _c in _cuts:
        try: _ss = max(0.0, min(SRC_DUR - .3, float(_c["ss"]))); _se = min(SRC_DUR, max(_ss + .3, float(_c["se"])))
        except Exception: continue
        _base = _byid.get(str(_c.get("id"))) or _byid.get(str(_c.get("from")))
        if _base is None: continue
        _s = dict(_base)
        if str(_c.get("id")) not in _byid:      # a piece made with Split: plain speaker video, no card or B-roll of its own
            _s.update({"id": str(_c["id"]), "kind": "aroll", "label": "Cut", "onscreen": [], "media": {}, "zoom": "none", "speech": ""})
        _s["start"] = round(_off, 2); _off += _se - _ss; _s["end"] = round(_off, 2); _s["_ss"] = round(_ss, 2); _s["_se"] = round(_se, 2); _plan.append(_s)
    if _plan:
        SCENES = _plan; DUR = SCENES[-1]["end"]; WC = P / "work_cut"; WC.mkdir(exist_ok=True)
        _tr = rd(W / "transcript.json", []) or []; _fc = rd(W / "faces.json", []) or []; _trn, _fcn = [], []
        for _s in SCENES:
            _a, _z, _o = _s["_ss"], _s["_se"], _s["start"]
            for _w in _tr:
                if _a - .02 <= _w["start"] < _z - .05: _trn.append({"text": _w["text"], "start": round(_o + _w["start"] - _a, 3), "end": round(_o + min(_w["end"], _z) - _a, 3)})
            for _f in _fc:
                if _a <= _f["t"] < _z: _fcn.append({**_f, "t": round(_o + _f["t"] - _a, 3)})
        (WC / "transcript.json").write_text(json.dumps(_trn)); (WC / "faces.json").write_text(json.dumps(_fcn))
        _key = hashlib.md5(json.dumps([[s["_ss"], s["_se"]] for s in SCENES] + [(W / "aroll_full.mp4").stat().st_mtime, bool(a.draft)]).encode()).hexdigest()
        if not (WC / "aroll_full.mp4").exists() or not (WC / "key.txt").exists() or (WC / "key.txt").read_text() != _key:
            _fg = ";".join(f"[0:v]trim=start={s['_ss']}:end={s['_se']},setpts=PTS-STARTPTS[v{i}];[0:a]atrim=start={s['_ss']}:end={s['_se']},asetpts=PTS-STARTPTS[a{i}]" for i, s in enumerate(SCENES))
            _fg += ";" + "".join(f"[v{i}][a{i}]" for i in range(len(SCENES))) + f"concat=n={len(SCENES)}:v=1:a=1[v][a]"
            (WC / "key.txt").unlink(missing_ok=True)
            _r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(W / "aroll_full.mp4"), "-filter_complex", _fg, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "24" if a.draft else "16",
                                 "-preset", "ultrafast" if a.draft else "veryfast", "-g", "12", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(WC / "aroll_full.mp4")], capture_output=True, text=True)
            if _r.returncode: sys.exit("could not cut the video: " + _r.stderr[-400:])
            (WC / "key.txt").write_text(_key)
        (WC / "cutout_hook.webm").unlink(missing_ok=True)       # the hook cutout belongs to the first seconds of the raw video: keep it only if the video still starts there
        if SCENES[0]["_ss"] < .05 and (W / "cutout_hook.webm").exists(): shutil.copy(W / "cutout_hook.webm", WC / "cutout_hook.webm")
        W = WC
BRAND = BR.get("brand", {}) or {}
for _k, _o in (ED.get("fonts") or {}).items():      # the realtor picked other fonts in the editor
    if _k in ("primaryFont", "secondaryFont") and isinstance(_o, dict) and _o.get("family"): BRAND[_k] = _o
ACC = BRAND.get("accent") or "#d6ff3d"; ACC2 = BRAND.get("accent2") or "#ffffff"
if str((BR or {}).get("style") or "") == "pixelband": ACC = "#FFC93C"      # Pixel Band: gold key words, blue cards, white pills
_LEMO_ACC = {"searchlight": "#FF6A2B", "lemo_keynote": "#B7F34A", "lemo_swiss": "#E30613", "lemo_deco": "#D9B25F", "lemo_pop": "#FFD21F", "lemo_riso": "#FF48B0"}
if str((BR or {}).get("style") or "") in _LEMO_ACC: ACC = _LEMO_ACC[str(BR.get("style"))]      # Lemo styles: their one accent colour
if str((BR or {}).get("style") or "") == "pinkpop": ACC = "#ee93f6"      # Pink Pop: every accent (cards, pills, glows) is the lilac of its key words
FAMILY = (BRAND.get("primaryFont") or {}).get("family") or "Archivo Black"; SECOND = (BRAND.get("secondaryFont") or {}).get("family") or "Playfair Display"
# every style has its own type family; a font the realtor picked (uploaded or changed in the editor) always wins
STYLE_FONTS = {"zoomwave": ("Archivo Black", "Inter"), "cleantypo": ("Inter", "EB Garamond"), "studiocut": ("Playfair Display", "EB Garamond"), "neonpulse": ("Oswald", "Inter"),
               "violetpop": ("Archivo Black", "Inter"), "podcastgold": ("EB Garamond", "Playfair Display"), "noirdoc": ("Inter", "Playfair Display"), "cyantour": ("Montserrat", "Inter"), "trailer": ("Playfair Display", "Inter"), "pinkpop": ("Montserrat", "Inter"), "pixelband": ("Archivo Black", "Inter"), "searchlight": ("Inter", "Inter"), "lemo_keynote": ("Inter", "JetBrains Mono"), "lemo_swiss": ("Inter", "Inter"), "lemo_deco": ("Playfair Display", "Outfit"), "lemo_pop": ("League Gothic", "Archivo Black"), "lemo_riso": ("Archivo Black", "Poppins"), "toon": ("Archivo Black", "Inter"), "arcade": ("Archivo Black", "Inter")}
_sf = STYLE_FONTS.get(str(BR.get("style") or ""))
if _sf:
    _picked = {k for k, o in (ED.get("fonts") or {}).items() if isinstance(o, dict) and o.get("family")}
    if "primaryFont" not in _picked and not (BRAND.get("primaryFont") or {}).get("files") and (BRAND.get("primaryFont") or {}).get("family") in (None, "", "Montserrat", "Archivo Black"): FAMILY = _sf[0]
    if "secondaryFont" not in _picked and not (BRAND.get("secondaryFont") or {}).get("files") and (BRAND.get("secondaryFont") or {}).get("family") in (None, "", "Playfair Display"): SECOND = _sf[1]
WARN = []; MISSING = []
def warn(m): WARN.append(m); print("warning:", m); activity.log(P, "Heads-up: " + str(m)[:200], "building")

def fontfile(spec):
    f = (spec or {}).get("files")
    if not f: return None
    cands = list(f.values()) if isinstance(f, dict) else (f if isinstance(f, list) else [f])
    for c in reversed(cands) if isinstance(f, dict) and "bold" in f else cands:
        for base in (P / c, P / "uploads" / "fonts" / pathlib.Path(str(c)).name, pathlib.Path(str(c))):
            if base.is_file(): return str(base)
    return None
DFILE, SFILE = fontfile(BRAND.get("primaryFont")), fontfile(BRAND.get("secondaryFont"))
BW = 400 if FAMILY in ("Archivo Black", "League Gothic") else 700 if FAMILY == "Oswald" else 600 if FAMILY == "EB Garamond" else 800
FACES = [f for f in (rd(W / "faces.json", []) or []) if f["box"]]
TR = rd(W / "transcript.json", []) or []
if not FACES: warn("no faces.json: type placement cannot avoid the face; run prep_reel.py")
FACE_TOP = min([f["box"][1] for f in FACES] or [500]); TOPSAFE, MARGIN, FACE_MARGIN, CHEST_BOTTOM = 120, 90, 28, 1500
CUT = W / "cutout_hook.webm"
CUT_LEN = 0.0
if CUT.exists():
    try: CUT_LEN = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(CUT)], capture_output=True, text=True).stdout.strip())
    except Exception: CUT_LEN = 3.0
fdir = pathlib.Path.home() / ".cache/hyperframes/fonts" / FAMILY.lower().replace(" ", "-")
_warned = set()
def metrics(text):
    files = [DFILE] if DFILE else sorted(glob.glob(str(fdir / "*.woff2")), key=os.path.getsize, reverse=True)
    for f in files:
        try:
            t = TTFont(f); cm = t.getBestCmap()
            if all(ord(c) in cm for c in set(text)):
                hm = t["hmtx"]; u = t["head"].unitsPerEm
                return sum(hm[cm[ord(c)]][0] for c in text) / u, t["hhea"].ascent / u, -t["hhea"].descent / u, (getattr(t["OS/2"], "sCapHeight", 0) or .7 * u) / u
        except Exception: pass
    if FAMILY not in _warned: _warned.add(FAMILY); warn(f"no font metrics for '{FAMILY}': text widths are estimated; check the frames")
    return .62 * len(text), .95, .25, .7

def head_top(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-ss", str(max(0, t)), "-i", str(CUT), "-frames:v", "1", "-vf", "scale=270:480", "-pix_fmt", "rgba", "-f", "rawvideo", "-"], capture_output=True).stdout
    al = np.frombuffer(raw, dtype=np.uint8).reshape(480, 270, 4)[:, :, 3][:, 70:200]
    return int(np.where((al > 128).sum(1) >= 4)[0][0]) * 4
def frects(s, e): return [(f["box"][0] - FACE_MARGIN, f["box"][1] - FACE_MARGIN + BP_DY, f["box"][0] + f["box"][2] + FACE_MARGIN, f["box"][1] + f["box"][3] * 1.05 + FACE_MARGIN + BP_DY) for f in FACES if s - .3 <= f["t"] <= e + .3]
def split_off(s, e):
    """top offset (px) of the speaker window in the bottom half (960 of 1920 px tall): the whole head, hair to chin, always stays inside"""
    bx = [f["box"] for f in FACES if s - .3 <= f["t"] <= e + .3] or [f["box"] for f in FACES]
    if not bx: return 270
    top = min(b[1] for b in bx); bot = max(b[1] + b[3] * 1.15 for b in bx)
    off = min(top - 150, (top + bot) / 2 - 430)
    return int(max(0, min(960, off, top - 60)))
def hit(r, fs): return any(not (r[2] <= f[0] or r[0] >= f[2] or r[3] <= f[1] or r[1] >= f[3]) for f in fs)
tok = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
def when(text, s, e):
    """start time of the first spoken word matching the text inside [s,e); None if it is not spoken"""
    want = [tok(x) for x in text.split() if tok(x)]
    if not want: return None
    ws = [w for w in TR if s - .05 <= w["start"] < e]
    for w in ws:
        if tok(w["text"]) == want[0]: return w["start"]
    for w in ws:   # "$5" "," "000" style splits: the spoken piece is a prefix of the text word
        if len(tok(w["text"])) >= 1 and want[0].startswith(tok(w["text"])) and tok(w["text"]): return w["start"]
    return None
rgb = lambda h: tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
ar, ag, ab = rgb(ACC)
CAPMODE = str((BR or {}).get("captions") or "off").lower()      # running captions replace the style's small lead-in lines
CAM = str((BR or {}).get("camera") or "standard").lower()      # camera motion intensity: off | subtle | standard | bold
CAM_LEVELS = {"subtle": {"in": 1.05, "out": 1.05, "pulse": 1.04}, "standard": {"in": 1.08, "out": 1.10, "pulse": 1.06}, "bold": {"in": 1.12, "out": 1.13, "pulse": 1.10}}
if CAM not in CAM_LEVELS and CAM != "off": CAM = "standard"
STYLE = str((BR or {}).get("style") or ""); NP = STYLE == "neonpulse"   # Neon Pulse: warm flash cuts, neon swoosh, chapter counter, teal-dark grade
SC = STYLE == "studiocut"
import searchlight as SLG; import style_pack as SP; NEW = STYLE in SP.IDS; PG = STYLE == "podcastgold"; BP = STYLE in SP.BP_CASE; LC = STYLE == "cleantypo"; CT = STYLE == "cyantour"; NOIR = STYLE == "noirdoc"; PK = STYLE == "pinkpop"; PXB = STYLE == "pixelband" or STYLE.startswith("lemo_")
BP_DY = 150 if BP else 0      # Behind the Person: the speaker sits lower in the frame so the word behind stays readable
if NOIR and "captions" not in ED: ED["captions"] = {"on": True, "pos": "lower", "color": "white", "size": 42, "dy": -230}   # the reference captions in small white type
if BP and "captions" not in ED: ED["captions"] = {"on": True, "pos": "lower", "color": "white", "size": 44, "dy": -150}   # Behind the Person: subtitles ride the chest
if SC and "captions" not in ED: ED["captions"] = {"on": True, "pos": "lower", "color": "white", "size": 40, "dy": -200}   # the reference shows small white captions on the chest
if PG and "captions" not in ED: ED["captions"] = {"on": True, "pos": "lower", "color": "white", "size": 52, "dy": -110}   # the reference captions every word group in small serif type   # violetpop, podcastgold, noirdoc, cyantour: see style_pack.py   # Studio Cut: light-leak open, bloom transitions, paper cards, moody warm grade
if CAPMODE in ("clean", "keyword", "bold"): ED["captions"] = {"on": False}      # a chosen caption preset replaces the style's own transcript captions
BGD = "#%02x%02x%02x" % tuple(round(c * .13 + 6 * .87) for c in (ar, ag, ab))
esc = lambda s: html.escape(str(s), quote=False)

TILE_JOBS = []
els, js, caps, layers, EV = [], [], [], [], []; FLASH = []; ZDEF = []; REPORT = []
sc_assets = OUT / "assets"; (sc_assets / "media").mkdir(parents=True, exist_ok=True)
def need(path_like, label):
    """resolve a media file; copy into assets/media; return the served path or None (and record it as missing)"""
    if not path_like: MISSING.append(f"{label}: no file named in the storyboard (media.file)"); return None
    c = pathlib.Path(path_like)
    for cand in (c, P / c, P / "generated" / c.name, P / "uploads" / "photos" / c.name, P / "uploads" / c.name, P / "assets_stock" / c.name):
        if cand.is_file():
            dest = sc_assets / "media" / cand.name
            if not dest.exists() or dest.stat().st_size != cand.stat().st_size: shutil.copy(cand, dest)
            return "assets/media/" + cand.name
    MISSING.append(f"{label}: file not found: {path_like}"); return None
GR = {"exposure": -0.08, "brightness": 0.0, "contrast": 1.08, "saturation": 0.94, "hue": 0.0} if SC else {"exposure": -0.1, "brightness": 0.0, "contrast": 1.1, "saturation": 1.06, "hue": -4.0} if NP else {"exposure": 0.0, "brightness": 0.0, "contrast": 1.0, "saturation": 1.0, "hue": 0.0}
if NEW: GR.update(SP.GRADE[STYLE])
for _k, _v in (ED.get("grade") or {}).items():
    if _k in GR and isinstance(_v, (int, float)): GR[_k] = float(_v)
NEUTRAL = abs(GR["exposure"]) < 1e-3 and abs(GR["brightness"]) < 1e-3 and abs(GR["contrast"] - 1) < 1e-3 and abs(GR["saturation"] - 1) < 1e-3 and abs(GR["hue"]) < .05
BAKE = (not a.draft) and not NEUTRAL
GH = hashlib.md5(json.dumps(GR, sort_keys=True).encode()).hexdigest()[:8]
def grade_filter():
    """the colour look as an ffmpeg filter chain; the interface previews the same maths with CSS (brightness x contrast x saturate x hue-rotate)"""
    parts = []; k = 2 ** GR["exposure"]
    if abs(k - 1) > 1e-4: parts.append("lutrgb=" + ":".join(f"{c}=clip(val*{k:.4f}\\,0\\,255)" for c in "rgb"))
    if abs(GR["brightness"]) > 1e-3 or abs(GR["contrast"] - 1) > 1e-3 or abs(GR["saturation"] - 1) > 1e-3:
        parts.append(f"eq=brightness={GR['brightness']:.3f}:contrast={GR['contrast']:.3f}:saturation={GR['saturation']:.3f}")
    if abs(GR["hue"]) > .05: parts.append(f"hue=h={GR['hue']:.1f}")
    return ",".join(parts)
def bake(rel, kind="video"):
    """graded copy of a file inside the build (final mode only); falls back to the original with a warning"""
    if not BAKE: return rel
    src = OUT / rel; dst_rel = f"assets/graded/{GH}_{pathlib.Path(rel).name}"; dst = OUT / dst_rel; dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime: return dst_rel
    vf = grade_filter()
    if kind == "video": cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", vf, "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "copy", str(dst)]
    elif kind == "alpha": cmd = ["ffmpeg", "-y", "-v", "error", "-c:v", "libvpx-vp9", "-i", str(src), "-vf", "format=gbrap," + vf + ",format=yuva420p", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "22", str(dst)]
    else: cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vf", vf, "-frames:v", "1", "-q:v", "2", str(dst)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or not dst.exists(): warn(f"could not apply the colour look to {rel}: {r.stderr[-200:].strip()} - used the original"); dst.unlink(missing_ok=True); return rel
    return dst_rel
def stock_by_name(name):
    for row in (rd(P / "stock_log.json", []) or []):
        if name and row.get("name") == name: return row["file"]
    return None
def photo_file(media):
    n = media.get("name") or ""
    base = pathlib.Path(n).name
    if (P / "uploads" / "photos" / base).is_file(): return "uploads/photos/" + base
    for ph in (BR.get("photos") or []):
        if ph.get("label") == n or pathlib.Path(ph.get("file", "")).name == base: return ph["file"]
    return n

# ---------------- designed graphics (the "Claude-made image", animated)
def fit(text, maxw, maxfs, minfs=40):
    w = metrics(text)[0]; return max(minfs, min(maxfs, int(maxw / max(w, .1))))
import icons as IC
def ctx_scenes(t, n=3):
    out = []
    for sc_ in SCENES:
        if sc_["end"] > t - .05 and len(out) < n: out.append(sc_)
    return out
def ctx_text(t, n=3):
    """what the speaker talks about from time t on (this scene and the next ones): speech, labels and on-screen words"""
    return " . ".join(" ".join([str(sc_.get("speech", "")), str(sc_.get("label", ""))] + [str(o.get("text", "")) for o in sc_.get("onscreen", [])]) for sc_ in ctx_scenes(t, n))
def ctx_icons(t, n):
    return IC.pick(ctx_text(t), n, [i for sc_ in ctx_scenes(t) for i in (sc_.get("icons") or [])])
SC_N = [0]
def sc_deco(k, region, t=0):
    """Studio Cut paper cards: a big faded chapter number, coloured sticky bars and three orange icon tiles, like the reference"""
    if not SC: return ""
    bars = "".join(f'<b style="top:{y}px;left:{x}px;width:{w}px;background:{c}"></b>' for (y, x, w, c) in ((70, 40, 380, "#2f6df6"), (130, 520, 300, "#ef3b3b"), (190, 40, 330, "#9be42b"), (250, 560, 330, "#a43df0")))
    tiles = "".join(f'<i>{IC.svg(g, 78)}</i>' for g in ctx_icons(t, 3))
    SC_N[0] += 1
    return f'<div class="gnum">{SC_N[0]}</div><div class="gbars" id="gb{k}">{bars}</div><div class="gtiles" id="gt{k}">{tiles}</div>'
def gfx(k, region, spec, brand_line, t, d):
    H = 960 if region == "half" else 1920; z = 5 if region == "half" else 7
    kind = spec.get("template", "stat"); inner = ""; items_sel = ".gi"
    if kind == "stat":
        v = spec.get("value", ""); fs = fit(v.upper() if spec.get("upper", True) else v, 780, 250); vh = esc(v)
        if STYLE == "pixelband" or STYLE.startswith("lemo_"):
            _w = v.split()
            if len(_w) >= 2: vh = " ".join(_w[:(len(_w) + 1) // 2]) + "<br>" + " ".join(_w[(len(_w) + 1) // 2:]); fs = fit(max(vh.split("<br>"), key=len).upper(), 860, 230)
            else: fs = fit(v.upper(), 860, 380)
        inner = f'<div class="gl gi">{esc(spec.get("label", ""))}</div><div class="gv gi" style="font-size:{fs}px">{vh}</div>' + (f'<div class="gs gi">{esc(spec["sub"])}</div>' if spec.get("sub") else "")
    elif kind == "list":
        its = (spec.get("items") or [])[:5]
        inner = f'<div class="gl gi">{esc(spec.get("title", ""))}</div>' + "".join(f'<div class="gr gi"><i></i><span>{esc(x)}</span></div>' for x in its)
    elif kind == "compare":
        def col(c): return f'<div class="gcol gi"><div class="gl">{esc(c.get("title", ""))}</div><div class="gv" style="font-size:{fit(str(c.get("value", "")), 330, 150)}px">{esc(c.get("value", ""))}</div><div class="gs">{esc(c.get("sub", ""))}</div></div>'
        inner = f'<div class="gcmp">{col(spec.get("left", {}))}<div class="gvs gi">VS</div>{col(spec.get("right", {}))}</div>'
    elif kind == "quote":
        inner = f'<div class="gq gi">&ldquo;{esc(spec.get("text", ""))}&rdquo;</div>' + (f'<div class="gl gi">{esc(spec["by"])}</div>' if spec.get("by") else "")
    elif kind == "cta":
        h = spec.get("headline", ""); inner = f'<div class="gv gi" style="font-size:{fit(h.upper(), 800, 190)}px">{esc(h)}</div>' + (f'<div class="gs gi">{esc(spec["sub"])}</div>' if spec.get("sub") else "") + (f'<div class="gl gi" style="margin-top:34px">{esc(brand_line)}</div>' if brand_line else "")
    elif kind == "slcard":
        _nm = esc(spec.get("name", "")); _fs = fit(spec.get("name", ""), 820, 170, 70)
        _cards = list(spec.get("cards") or []) + ([{"big": spec["big"], "sm": spec.get("sub", "")}] if spec.get("big") else [])
        _ch = "".join(f'<div class="gcardb t2 gi">' + (f'<div class="gbig" style="font-size:{fit(c["big"], 740, 150, 60)}px">{esc(c["big"])}</div>' if c.get("big") else "") + f'<div class="gsm{" only" if not c.get("big") else ""}">{esc(c.get("sm", ""))}</div></div>' for c in _cards)
        inner = (f'<div class="gl gi">{esc(spec.get("lead", ""))}</div>' if spec.get("lead") else "") + (f'<div class="gname gi" style="font-size:{_fs}px"><b>{_nm}</b></div><svg class="gwave gi" viewBox="0 0 520 26"><path d="M4 14q22-14 44 0t44 0t44 0t44 0t44 0t44 0t44 0t44 0t44 0t44 0t44 0" stroke="#FF6A2B" stroke-width="7" fill="none" stroke-linecap="round"/></svg>' if spec.get("name") else "") + _ch + (f'<div class="gs gi">{esc(spec["tail"])}</div>' if spec.get("tail") else "")
    elif kind == "sldiagram":
        def _bx(c): return f'<div class="gcardb t2 gi">' + (f'<div class="gbig" style="font-size:{fit(c["big"], 740, 130, 60)}px">{esc(c["big"])}</div>' if c.get("big") else "") + (f'<div class="gsm">{esc(c.get("sm", ""))}</div>' if c.get("sm") else "") + '</div>'
        inner = (f'<div class="gl gi">{esc(spec.get("lead", ""))}</div>' if spec.get("lead") else "") + _bx(spec.get("from", {})) + '<svg class="garrow gi" viewBox="0 0 60 150"><path d="M30 4V128M8 104L30 136L52 104" stroke="#FF6A2B" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>' + _bx(spec.get("to", {}))
    elif kind == "pills":
        inner = (f'<div class="gl gi">{esc(spec["lead"])}</div>' if spec.get("lead") else "") + "".join(f'<div class="gpill gi">{esc(x)}</div>' for x in (spec.get("items") or [])[:4])
    elif kind == "band":
        inner = (f'<div class="gl gi">{esc(spec["lead"])}</div>' if spec.get("lead") else "") + f'<div class="gband gi">{esc(spec.get("text", ""))}</div>' + (f'<div class="gtag gi">{esc(spec["tag"])}</div>' if spec.get("tag") else "")
    elif kind == "laptop":
        sg = "".join(f'<div class="gsug">{esc(x)}</div>' for x in (spec.get("suggestions") or [])[:4])
        inner = f'<div class="glap gi"><div class="gscr"><div class="gnav"><b>{esc(spec.get("brand", "My Store"))}</b><span>Home</span><span>Shop</span><span>Contact</span></div><div class="gsb"><span>{esc(spec.get("query", ""))}</span><u></u></div>{sg}</div><div class="gbase"></div></div>' + (f'<div class="gl gi">{esc(spec["lead"])}</div>' if spec.get("lead") else "")
    else: raise SystemExit("unknown graphic template: " + kind)
    layers.append(f'<div id="g{k}" class="gfx {spec.get("tone", "")} clip" data-start="{t}" data-duration="{d}" data-track-index="{80 + k}" style="top:0;height:{H}px;z-index:{z}"><div class="blob b1" id="g{k}a"></div><div class="blob b2" id="g{k}b"></div>{sc_deco(k, region, t)}<div class="gwrap" id="gw{k}" data-ed="media" data-label="Card: {html.escape(str(spec.get("label") or spec.get("value") or spec.get("title") or spec.get("headline") or "card")[:28], quote=True)}"><div class="gcard" id="gc{k}">{inner}</div></div></div>')
    js.append(f'gfxin({k},{t},{d});')
    if SC: js.append(f'scdeco({k},{t},{d});')

def motion(sel, t, d, preset, k):
    p = preset if preset in ("kenburns", "push", "pan", "float") else ("kenburns" if k % 2 else "pan")
    d2 = max(.2, d - .32); t2 = round(t + .32, 2)
    js.append(f'tl.fromTo("{sel}",{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power3.out"}},{t});')
    if p == "kenburns": js.append(f'tl.fromTo("{sel}",{{scale:1,xPercent:-1.5}},{{scale:1.14,xPercent:1.5,duration:{d2:.2f},ease:"none"}},{t2});')
    elif p == "push": js.append(f'tl.fromTo("{sel}",{{scale:1.18}},{{scale:1,duration:{d2:.2f},ease:"none"}},{t2});')
    elif p == "pan": js.append(f'tl.fromTo("{sel}",{{scale:1.12,xPercent:4}},{{scale:1.12,xPercent:-4,duration:{d2:.2f},ease:"none"}},{t2});')
    else: js.append(f'tl.fromTo("{sel}",{{y:22,rotate:-1.2,scale:1}},{{y:-22,rotate:1.2,scale:1.04,duration:{d2:.2f},ease:"sine.inOut"}},{t2});')

# ---------------- editable elements: the Edit tab moves/resizes these by id, the page script applies edits.json at load
def ded(top, fs, k, left, label): return f'data-ed="text" data-top="{top}" data-fs="{fs}" data-k="{k:.4f}" data-left="{left}" data-label="{html.escape(str(label), quote=True)}"'
def mwrap(k, z, H, inner, label): return f'<div class="mwin" style="height:{H}px;z-index:{z}"><div class="mwt" id="mw{k}" data-ed="media" data-label="{html.escape(str(label), quote=True)}">{inner}</div></div>'

# ---------------- scenes
kind_region = {"aroll": None, "broll_split": "half", "card_split": "half", "broll_full": "full", "card_full": "full", "cta": "full"}
word_i = 0; hero_n = 0; first_front = {}
prev_plain = True
for si, s in enumerate(SCENES, 1):
    s0, e0 = round(float(s["start"]), 2), round(float(s["end"]), 2); d = round(e0 - s0, 2)
    media = s.get("media") or {}; kind = s.get("kind", "aroll"); removed = bool(s.get("removed"))
    texts = [] if removed else [x for x in s.get("onscreen", []) if (x.get("text") or "").strip()]
    by = lambda *roles: [x["text"].strip() for x in texts if x.get("role") in roles]
    src = media.get("source", "aroll"); region = kind_region.get(kind)
    if removed or (region and src == "aroll"):
        if region and src == "aroll" and not removed: warn(f"scene {si} ({s.get('label')}): layout '{kind}' with 'Me on camera' - shown as a designed card instead")
        else: region = None
    if region is None: src = "aroll"
    elif src == "aroll": src = "card"
    sfx_on = not (s.get("sfx") or {}).get("mute")
    def ev(t, cat):
        if sfx_on: EV.append({"t": round(t, 2), "cat": cat})
    keys, conns, cap, ctas = by("keyword", "hook"), by("connector"), by("caption"), by("cta")
    # ---- visual layer for non-aroll scenes
    if region:
        k = si
        if src == "card":
            spec = dict(media.get("spec") or {})
            if kind == "cta" or spec.get("template") == "cta":
                spec.setdefault("template", "cta"); spec.setdefault("headline", (ctas or keys or [s.get("label", "")])[0]); spec.setdefault("sub", (ctas[1:] or cap or [""])[0] if (ctas[1:] or cap) else "")
                ba = [BRAND.get(x, "") for x in ("agent", "brokerage", "phone", "handle")]; bl = "  ·  ".join(x for x in ba if x)
                gfx(k, region, spec, bl, s0, d); ev(s0 + .1, "cta" if e0 >= DUR - .1 else "card"); keys, cap, ctas = [], [], []
            else:
                if "template" not in spec:
                    val = (keys or cap or [s.get("label", "")])[0]; lab = s.get("label", "")
                    spec = {"template": "stat", "label": "" if tok(val) in tok(lab) or tok(lab) in tok(val) else lab, "value": val, "sub": " ".join(conns)}
                    if keys: keys = keys[1:]
                    elif cap: cap = cap[1:]
                gfx(k, region, spec, "", s0, d); ev(s0 + .1, "card")
        else:
            cls = "mimg" if region == "half" else "mimgf"
            if src == "photo": f = need(photo_file(media), f"scene {si} photo"); fit_ = media.get("fit", "cover")
            elif src == "stock": f = need(media.get("file") or stock_by_name(media.get("name")), f"scene {si} stock video: run fetch_broll.py for it (name '{media.get('name')}')"); fit_ = "cover"
            elif src in ("image", "generated"): f = need(media.get("file"), f"scene {si} image Claude should make and save to generated/"); fit_ = media.get("fit", "contain")
            else: raise SystemExit(f"scene {si}: unknown media source '{src}'")
            if f:
                f = bake(f, "image") if (BAKE and src in ("photo", "image") and not f.lower().endswith(".svg")) else (bake(f, "video") if (BAKE and src == "stock") else f)
                z = 5 if region == "half" else 7; H = 960 if region == "half" else 1920
                if PG and fit_ != "contain":      # Podcast Gold: B-roll sits in a rounded frame on a cream card
                    layers.append(f'<div id="cr{k}" class="pgcream clip" data-start="{s0}" data-duration="{d}" data-track-index="{80 + k}" style="top:0;height:{H}px;z-index:{z}"></div>'); cls = cls + " pgf"
                lab = ("Photo: " if src == "photo" else "Video: " if src == "stock" else "Image: ") + str(media.get("name") or pathlib.Path(f).stem)[:26]
                if fit_ == "contain" and src != "stock":
                    layers.append(f'<div id="g{k}" class="gfx clip" data-start="{s0}" data-duration="{d}" data-track-index="{80 + k}" style="top:0;height:{H}px;z-index:{z}"><div class="blob b1" id="g{k}a"></div><div class="blob b2" id="g{k}b"></div></div>')
                    js.append(f'tl.fromTo("#g{k}",{{opacity:0}},{{opacity:1,duration:.2}},{s0});tl.fromTo("#g{k}a",{{x:-120,y:-60}},{{x:140,y:80,duration:{d},ease:"sine.inOut"}},{s0});tl.fromTo("#g{k}b",{{x:120,y:90}},{{x:-110,y:-70,duration:{d},ease:"sine.inOut"}},{s0});')
                    layers.append(mwrap(k, z + 1, H, f'<img id="m{k}" class="{cls} cont clip" src="{f}" data-start="{s0}" data-duration="{d}" data-track-index="{85 + k}">', lab))
                    motion(f"#m{k}", s0, d, media.get("motion", "float"), k)
                elif src == "stock":
                    layers.append(mwrap(k, z, H, f'<video id="m{k}" class="{cls} clip" src="{f}" muted playsinline data-start="{s0}" data-duration="{d}" data-track-index="{85 + k}"></video>', lab))
                    motion(f"#m{k}", s0, d, "push" if k % 2 else "kenburns", k)
                else:
                    layers.append(mwrap(k, z, H, f'<img id="m{k}" class="{cls} clip" src="{f}" data-start="{s0}" data-duration="{d}" data-track-index="{85 + k}">', lab))
                    motion(f"#m{k}", s0, d, media.get("motion", ""), k)
                ev(s0 + .1, "card")
                if CT:      # Cyan Tour: footage arrives out of a motion blur and leaves into one
                    js.append(f'tl.fromTo("#mw{k}",{{filter:"blur(26px) brightness(1.3)"}},{{filter:"blur(0px) brightness(1)",duration:.55,ease:"power2.out",immediateRender:false}},{s0});tl.to("#mw{k}",{{filter:"blur(20px) brightness(1.2)",duration:.22,ease:"power2.in",immediateRender:false}},{round(e0 - .25, 2)});')
            cap = cap if PG else cap + keys; keys = []     # on a picture, spoken keywords become pills (Podcast Gold: the captions carry them)
        if region == "half":
            layers.append(f'<div class="mwin" style="top:960px;height:960px;z-index:9"><div class="mwt" id="sw{k}" data-ed="media" data-label="You (bottom half)"><video id="sv{k}" class="splitv clip" style="top:-{split_off(s0, s0 + d)}px" src="@AROLL@" muted playsinline data-start="{s0}" data-duration="{d}" data-media-start="{s0}" data-track-index="{90 + k}"></video></div></div><div id="seam{k}" class="seam clip" data-start="{s0}" data-duration="{d}" data-track-index="{95 + k}"></div>')
        # caption pills spread over the scene
        pills = cap + ([] if region else [])
        if pills:
            span = (d - .6) / len(pills); top = 740 if region == "half" else 1250
            for j, tx in enumerate(pills):
                cs = round(s0 + .5 + j * span, 2); ce = round(min(e0 - .05, cs + max(span, 1.2)), 2)
                caps.append(f'<div id="fc{k}_{j}" class="bcap{" bband" if (STYLE == "pixelband" and len(tx) > 34) else ""} clip" {ded(top, 60, 0, 60, tx)} data-start="{cs}" data-duration="{round(ce - cs, 2)}" data-track-index="{60 + j}" style="top:{top}px">{esc(tx)}</div>'); js.append(f'pop("#fc{k}_{j}",{cs});'); ev(cs, "caption")
        key_pairs = []
    else:
        key_pairs = keys
    if si > 1 and (region or not prev_plain): FLASH.append(s0); ev(s0, "transition")
    prev_plain = region is None
    if NOIR and region is None and s.get("look") == "mono":      # Noir Doc: emphasis moments turn black and white
        layers.append(f'<div id="mono{si}" class="mono clip" data-start="{s0}" data-duration="{d}" data-track-index="{70 + si}"></div>'); js.append(f'tl.fromTo("#mono{si}",{{opacity:0}},{{opacity:1,duration:.35,ease:"power1.inOut"}},{s0});')
    if STYLE == "searchlight" and not removed:       # Search Spotlight overlays: top copy that lights up word by word, label chip, typed search bar, floating search pills
        for _oi, _ov in enumerate(s.get("overlays") or []):
            if _ov.get("type") == "photo": _ov = dict(_ov, src=need(_ov.get("file"), f"scene {si} photo"))
            _oh, _oj = SLG.build(f"{si}_{_oi}", s0, e0, _ov)
            if _oh: caps.append(_oh); js.append(_oj)
    # ---- speaker scenes: words
    if region is None:
        if cap:                                     # a pill over the speaker sits at the chest, clear of the face
            for j, tx in enumerate(cap):
                cs = round(s0 + .5 + j * ((d - .6) / len(cap)), 2); ce = round(min(e0 - .05, cs + 1.6), 2)
                caps.append(f'<div id="fc{si}_{j}" class="bcap clip" {ded(1560, 60, 0, 60, tx)} data-start="{cs}" data-duration="{round(ce - cs, 2)}" data-track-index="{60 + j}" style="top:1560px">{esc(tx)}</div>'); js.append(f'pop("#fc{si}_{j}",{cs});'); ev(cs, "caption")
        if ctas and not key_pairs: key_pairs = ctas
        n = len(key_pairs); times = []
        for j, tx in enumerate(key_pairs):
            t0 = when(tx, s0, e0)
            if t0 is None: t0 = s0 + .3 + j * ((d - .5) / max(n, 1))
            times.append(round(max(t0, s0 + .1), 2))
        starts = list(times)       # a word pulled earlier to keep its minimum length must also end the word before it
        for j in range(n):
            he_ = min(times[j + 1] if j + 1 < n else times[j] + 1.8, e0 - .1)
            if he_ - times[j] < .5: starts[j] = max(s0, round(he_ - .6, 2))
        for j, tx in enumerate(key_pairs):
            hs = starts[j]; he = round(min(starts[j + 1] if j + 1 < n else times[j] + 1.8, e0 - .1), 2)
            if he - hs < .5: hs = max(s0, round(he - .6, 2))
            word_i += 1; i = word_i; txt = tx.lower() if (BP and SP.BP_CASE[STYLE] == "lower") else tx if (PG or LC) else tx.upper() if not SC else tx.title()
            col = ["white", "A", "B"][(i - 1) % 3]; cls = {"white": "cw", "A": "cA", "B": "cB"}[col]
            w, asc, desc, capH = metrics(txt); fr = frects(hs, he)
            if NOIR: w += .24 * len(txt); 

            is_hook = any(x.get("role") == "hook" and x["text"].strip() == tx for x in texts)
            behind = bool((is_hook or BP) and CUT_LEN and hs < CUT_LEN - .4)
            if behind: he = round(min(he, CUT_LEN), 2)      # the cutout only exists for its own length
            if behind:
                ht = sum(head_top(t) for t in (hs, (hs + he) / 2, he - .05)) / 3 + BP_DY; BL = round(ht + 12)
                if fr and BL > min(f[1] for f in fr) + FACE_MARGIN: warn(f"hook '{tx}': head top is close to the face box; check the frame")
                fs = round(min((BL - 90) / capH, (1080 - 2 * MARGIN) / w))
                if PXB:      # Pixel Band hook: huge gold word whose lower part tucks behind the head, like the reference
                    fs = round(min((1080 - 120) / w, 300)); BL = max(round(ht + fs * capH * .42), round(60 + fs * capH))
                if BP:      # Behind the Person: the word is huge, fills the width and tucks behind the head (the lower third of the letters is hidden by the speaker)
                    fs = round(min((1080 - 56) / w, 520) * .9); BL = max(round(ht + fs * capH * .08), round(70 + fs * capH))
                top = round(BL - fs * ((1 - (asc + desc)) / 2 + asc))
                kk = (1 - (asc + desc)) / 2 + asc
                els.append(f'<div id="h{i}" class="hero {cls} clip" {ded(top, fs, kk, 0, txt)} data-start="{hs}" data-duration="{round(he - hs, 2)}" data-track-index="{10 + i}" style="top:{top}px;font-size:{fs}px">{esc(txt)}</div>'); REPORT.append((tx, "behind", fs, hs))
            else:
                zt = (max(f[3] for f in fr) if fr else 1000) + 4; small = (conns[j] if j < len(conns) else None) if CAPMODE not in ("clean", "keyword", "bold") else None; sh = 96 if small else 0
                fs = round(min((CHEST_BOTTOM - zt - sh) / capH, (1080 - 2 * MARGIN) / w)); placed = False
                if PG: fs = min(fs, 150)      # editorial serif phrases stay modest
                if NOIR: fs = min(fs, 92)      # wide-tracked titles stay modest
                if STYLE == "violetpop": fs = min(fs, 120)      # purple key-word pills stay compact
                if LC: fs = min(fs, 118)      # Clean Typo: quiet, light type
                if SC: fs = min(fs, 130)      # stacked headline stays modest
                if CT: fs = round(fs * .86)    # 800-weight glow type is wider than the measured face
                XS = PKL = PKT = None; HTXT = None
                if PK:      # Pink Pop (cloned from a Pinterest reel): a big lilac word sits just above the head, a thin white lead-in tucked into its top-left corner
                    fs = round(min(205, (1080 - 2 * MARGIN) / w)); y0 = min([f[1] for f in fr] or [FACE_TOP]); cx = sum((f[0] + f[2]) / 2 for f in fr) / len(fr) if fr else 540
                    _lh = 0; _wd = txt.split()
                    if len(_wd) >= 3 and (1080 - 2 * MARGIN) / w < 125:      # long phrase: two lines, bigger and clear of the head
                        _h = (len(_wd) + 1) // 2; _l1, _l2 = " ".join(_wd[:_h]), " ".join(_wd[_h:]); _w2 = max(metrics(_l1)[0], metrics(_l2)[0])
                        fs = round(min(165, (1080 - 2 * MARGIN) / _w2)); _lh = round(fs * .98); HTXT = esc(_l1) + "<br>" + esc(_l2)
                    BLp = max(round(TOPSAFE + 90 + capH * fs + _lh + (60 if small else 0)), round(y0 - (130 if HTXT else 50))) - _lh; top = round(BLp - fs * ((1 - (asc + desc)) / 2 + asc))
                    PKL = 64; PKT = round(BLp - capH * fs - 64); XS = f"left:{PKL}px;width:{(1080 - 2 * PKL) if HTXT else round(w * fs) + 80}px;"; placed = True
                if PXB:      # Pixel Band (cloned from a Pinterest explainer): big gold words stacked in up to two lines, centred on the chest, white lead-in above
                    _wd = txt.split(); fs = round(min(150, (1080 - 2 * MARGIN) / w)); _lh = 0
                    if len(_wd) >= 2 and (1080 - 2 * MARGIN) / w < 120:
                        _h = (len(_wd) + 1) // 2; _l1, _l2 = " ".join(_wd[:_h]), " ".join(_wd[_h:]); _w2 = max(metrics(_l1)[0], metrics(_l2)[0])
                        fs = round(min(135, (1080 - 2 * MARGIN) / _w2)); _lh = round(fs * .98); HTXT = esc(_l1) + "<br>" + esc(_l2)
                    BLp = CHEST_BOTTOM - 30 - _lh * 0; top = round(BLp - _lh - fs * ((1 - (asc + desc)) / 2 + asc)); XS = f"left:50px;width:980px;"; placed = True
                while fs >= 90 and not placed:
                    top = round(CHEST_BOTTOM - fs * ((1 - (asc + desc)) / 2 + asc)); rect = (540 - w * fs / 2, CHEST_BOTTOM - capH * fs - sh, 540 + w * fs / 2, CHEST_BOTTOM)
                    if not hit(rect, fr): placed = True; break
                    fs -= 8
                if not placed: warn(f"scene {si}: '{tx}' does not fit below the chin without covering the face - skipped"); continue
                kk = (1 - (asc + desc)) / 2 + asc
                els.append(f'<div id="h{i}" class="hero front {cls} clip" {ded(top, fs, kk, (PKL or 0), txt)}{(" data-t=" + chr(34) + esc(txt) + chr(34)) if CT else ""} data-start="{hs}" data-duration="{round(he - hs, 2)}" data-track-index="{10 + i}" style="{XS or ""}top:{top}px;font-size:{fs}px{';line-height:.98' if HTXT else ''}">{HTXT or esc(txt)}</div>'); REPORT.append((tx, "front", fs, hs)); first_front.setdefault(si, hs)
                if CT: TILE_JOBS.append((hs, he, fr))
                if small:
                    els.append(f'<div id="s{i}" class="small clip" {ded((PKT if PK else round(CHEST_BOTTOM - capH * fs - 88)), 50, 0, (PKL + 6 if PK else round(540 - w * fs / 2)), small)} data-start="{round(hs - .33, 2)}" data-duration="{round(he - hs + .33, 2)}" data-track-index="{40 + i}" style="left:{(PKL + 6 if PK else round(540 - w * fs / 2))}px;top:{(PKT if PK else round(CHEST_BOTTOM - capH * fs - 88))}px">{esc(small)}</div>'); js.append(f'conn("#s{i}",{round(hs - .33, 2)});'); ev(hs - .33, "connector")
            ev(hs, "word"); js.append(f'{"heroCT" if CT and "hero front" in els[-1] + (els[-2] if len(els) > 1 else "") else "hero"}("#h{i}",{hs},{-2 if i % 2 else 1},{round(he - hs, 2)});')
        # zoom emphasis: ends at scale 1.0 before the first front word (the realtor can move/resize/add zooms in the Edit tab)
        z = s.get("zoom", "none")
        if (SC or NP or NEW) and z == "none" and (si == 1 or s0 in FLASH): z = "out" if (SC or STYLE == "noirdoc") else "in"   # Studio Cut: push in at the open, punch on every cut back
        if z != "none" and not removed:
            if CAM == "off" or (ZDEF and s0 - ZDEF[-1]["t"] < 3.0): continue      # camera moves only where they mean something: never two within 3 s
            sc = CAM_LEVELS[CAM][z]; limit = (first_front.get(si, e0) - .05) - s0
            dz = round(min(.9, limit, d - .1), 2)
            if dz < .45: warn(f"scene {si}: no room for the '{z}' zoom before the first word - skipped")
            else: ZDEF.append({"id": f"z{len(ZDEF) + 1}", "type": z, "t": s0, "d": dz, "amt": round(sc - 1, 3)})
# ---- caption engine (Phase 5 of references/pro-editor-spec.md): brief.captions = off | clean | keyword | bold ----
CAPCSS = ""
CTA_T0 = round(DUR - min(2.6, max(1.6, DUR * .06)) - .05, 2) if ((BR or {}).get("graphics") or {}).get("cta") else DUR      # captions make room for the CTA card
if CAPMODE in ("clean", "keyword", "bold") and TR:
    STOP = set("the a an and or but so to of in on at for with from that this these those is are was were be been it its it's i i'm you your we they he she not no do does did have has had will would can could just very really about into out up down as if than then there here what when who how which my our their me us them like".split())
    def _end(w): return w["text"].rstrip('"\'\u201d\u2019)').endswith((".", "?", "!"))
    groups, cur = [], []
    for k, w in enumerate(TR):
        if cur and (len(cur) >= (3 if CAPMODE == "bold" else 5) or w["start"] - cur[-1]["end"] > .35 or _end(cur[-1]) or (cur[-1]["text"].endswith(",") and len(cur) >= 3) or w["end"] - cur[0]["start"] > 2.6):
            groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    for gi, g in enumerate(groups):
        g0 = round(max(0, g[0]["start"] - .05), 2); nxt = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else DUR + 1
        g1 = round(min(g[-1]["end"] + .12, nxt - .02, DUR, CTA_T0), 2)
        if g1 - g0 < .3: continue
        kws = sorted([w for w in g if (re.sub(r"[^a-z0-9$%']", "", w["text"].lower()) not in STOP and len(re.sub(r"[^A-Za-z0-9$%]", "", w["text"])) >= 5) or re.search(r"\d", w["text"])], key=lambda w: -len(w["text"]))[:2]
        spans = []
        for wi, w in enumerate(g):
            t = html.escape(w["text"].upper() if CAPMODE == "bold" else w["text"]); isk = CAPMODE == "keyword" and w in kws
            spans.append(f'<span class="cw{" kw" if isk else ""}" data-t="{w["start"]}">{t}</span>')
        els.append(f'<div id="cg{gi}" class="capg cap-{CAPMODE} clip" data-start="{g0}" data-duration="{round(g1 - g0, 2)}" data-track-index="{70 + gi % 8}">{" ".join(spans)}</div>')
        js.append(f'(function(){{const el=document.getElementById("cg{gi}");if(!el)return;tl.fromTo(el,{{opacity:0,y:14}},{{opacity:1,y:0,duration:.16,ease:"power2.out",immediateRender:false}},{g0});tl.to(el,{{opacity:0,duration:.1,ease:"power1.in"}},{round(g1 - .1, 2)});'
                  f'el.querySelectorAll(".cw").forEach(sp=>{{const t=+sp.dataset.t;tl.set(sp,{{className:"cw"+(sp.classList.contains("kw")?" kw":"")}},{g0});tl.set(sp,{{className:"cw on"+(sp.classList.contains("kw")?" kw":"")}},t);}});}})();')
    CAPCSS = """
.capg{position:absolute;left:70px;width:940px;top:1330px;text-align:center;z-index:30;line-height:1.18;pointer-events:none}
.capg .cw{display:inline-block;margin:0 .13em;transition:none}
.cap-clean{font-family:'Inter',sans-serif;font-weight:600;font-size:54px;color:#fff;-webkit-text-stroke:2px rgba(0,0,0,.55);paint-order:stroke fill;text-shadow:0 3px 16px rgba(0,0,0,.6)}
.cap-clean .cw{opacity:.8}.cap-clean .cw.on{opacity:1}
.cap-keyword{font-family:'Montserrat',sans-serif;font-weight:800;font-size:60px;color:#fff;-webkit-text-stroke:3px rgba(0,0,0,.6);paint-order:stroke fill;text-shadow:0 4px 18px rgba(0,0,0,.6)}
.cap-keyword .cw{opacity:.85}.cap-keyword .cw.on{opacity:1}.cap-keyword .cw.kw.on{color:var(--accent);transform:scale(1.07)}
.cap-bold{font-family:'Montserrat',sans-serif;font-weight:900;font-size:64px;letter-spacing:0;color:#fff;-webkit-text-stroke:3px #000;paint-order:stroke fill;text-shadow:0 6px 0 rgba(0,0,0,.45)}
.cap-bold .cw{padding:0 .14em;border-radius:.22em;margin:0 .06em}.cap-bold .cw.on{background:var(--accent);color:#07140d;-webkit-text-stroke:0}
"""
# ---- graphics: lower third and CTA end card (Phase 8): brief.graphics = {"lowerThird": true, "cta": "DM me PREAPPROVE"} ----
GFX = (BR or {}).get("graphics") or {}; GFXCSS = ""
if GFX.get("lowerThird") and (BRAND.get("agent") or BRAND.get("name") or BRAND.get("brokerage")):
    _n = html.escape(str(BRAND.get("agent") or BRAND.get("name") or "")); _b = html.escape(" | ".join(x for x in [str(BRAND.get("brokerage") or ""), str(BRAND.get("handle") or "")] if x))
    _t0 = float(GFX.get("lowerThirdAt", .8)); _d = min(3.2, DUR - _t0 - .2)
    els.append(f'<div id="lt" class="ltx clip" data-start="{_t0}" data-duration="{_d}" data-track-index="90"><div class="ltb"></div><div class="ltn">{_n}</div><div class="lts">{_b}</div></div>')
    js.append(f'(function(){{const el=document.getElementById("lt");if(!el)return;tl.fromTo(el.querySelector(".ltb"),{{scaleY:0}},{{scaleY:1,duration:.3,ease:"power3.out",immediateRender:false,transformOrigin:"50% 100%"}},{_t0});tl.fromTo(el.querySelectorAll(".ltn,.lts"),{{x:-40,opacity:0}},{{x:0,opacity:1,duration:.35,ease:"power3.out",stagger:.08,immediateRender:false}},{_t0 + .12});tl.to(el,{{x:-80,opacity:0,duration:.3,ease:"power2.in"}},{round(_t0 + _d - .3, 2)});}})();')
    GFXCSS += ".ltx{position:absolute;left:60px;top:190px;width:640px;height:132px;z-index:40}.ltb{position:absolute;left:0;top:0;width:8px;height:100%;background:var(--accent);border-radius:4px}.ltn{position:absolute;left:26px;top:8px;font-family:var(--fd);font-weight:800;font-size:54px;color:#fff;text-shadow:0 3px 14px rgba(0,0,0,.6);white-space:nowrap}.lts{position:absolute;left:26px;top:76px;font-family:var(--fb);font-weight:600;font-size:34px;color:#fff;opacity:.92;text-shadow:0 2px 10px rgba(0,0,0,.6);white-space:nowrap}\n"
if GFX.get("cta"):
    _c = html.escape(str(GFX["cta"])); _d2 = min(2.6, max(1.6, DUR * .06)); _t1 = round(DUR - _d2 - .05, 2)
    els.append(f'<div id="ctab" class="ctax clip" data-start="{_t1}" data-duration="{_d2}" data-track-index="91">{_c}</div>')
    js.append(f'(function(){{const el=document.getElementById("ctab");if(!el)return;tl.fromTo(el,{{scale:.7,opacity:0,y:30}},{{scale:1,opacity:1,y:0,duration:.4,ease:"back.out(1.5)",immediateRender:false}},{_t1});}})();')
    GFXCSS += ".ctax{position:absolute;left:90px;width:900px;top:1330px;padding:30px 24px;text-align:center;z-index:41;border-radius:80px;background:var(--accent);color:#07140d;font-family:var(--fd);font-weight:800;font-size:56px;box-shadow:0 10px 36px rgba(0,0,0,.35)}\n"
ZOOMS = ED["zooms"] if isinstance(ED.get("zooms"), list) else ZDEF
for zz in ZOOMS:
    if zz.get("type") in ("in", "out", "pulse") and not any(s_["start"] <= zz["t"] < s_["end"] and (s_.get("sfx") or {}).get("mute") for s_ in SCENES): EV.append({"t": round(zz["t"] + zz["d"], 2), "cat": "zoom"})
if CT: FLASH.append(round(max(DUR - .7, 0), 2))      # the reference ends on a white flash
HAS_CUT = bool(CUT_LEN) and any(r[1] == "behind" for r in REPORT)

# ---------------- full transcript captions: one line per sentence/phrase, text editable in the Edit tab
CAPS_ON = bool((ED.get("captions") or {}).get("on"))
def cap_lines():
    lines, cur = [], []
    for w in TR:
        if cur and (len(cur) >= (3 if PG else 4 if (NOIR or SC) else 6) or w["start"] - cur[-1]["end"] > .7 or re.search(r"[.!?]$", cur[-1]["text"].strip())): lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    out = []
    for i, ln in enumerate(lines):
        t0 = round(ln[0]["start"], 2); nxt = lines[i + 1][0]["start"] if i + 1 < len(lines) else DUR
        t1 = round(min(nxt, ln[-1]["end"] + .35, DUR), 2); text = re.sub(r"\s+([,.!?;:%])", r"\1", " ".join(w["text"].strip() for w in ln)).strip()
        if t1 - t0 >= .25 and text: out.append((f"cl{i + 1}", t0, round(t1 - t0, 2), text))
    return out
CAPL = cap_lines() if (a.draft or CAPS_ON) else []
if CT and TILE_JOBS:      # Cyan Tour: rounded photo tiles float beside the speaker on every other keyword (photos come from the B-roll in this video)
    _src = []
    for _f in sorted((OUT / "assets" / "media").glob("*")):
        if _f.name.startswith(("tile_", "aroll")) or _f.suffix.lower() not in (".mp4", ".mov", ".webm", ".jpg", ".jpeg", ".png"): continue
        if _f.suffix.lower() in (".jpg", ".jpeg", ".png"): _src.append("assets/media/" + _f.name); continue
        _j = _f.parent / ("tile_" + _f.stem + ".jpg")
        if not _j.exists(): subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "1", "-i", str(_f), "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "3", str(_j)], capture_output=True)
        if _j.exists(): _src.append("assets/media/" + _j.name)
    _n = 0
    for _k, (_hs, _he, _fr) in enumerate(TILE_JOBS):
        if not _src or _k % 2: continue
        _fx0 = min([f[0] for f in _fr] or [330]); _fx1 = max([f[2] for f in _fr] or [750]); _fy0 = min([f[1] for f in _fr] or [560])
        _spots = []
        if _fx0 - 30 >= 210: _w = min(300, int(_fx0 - 50)); _spots += [(30, max(300, int(_fy0 - 60)), _w, -6), (30, max(300, int(_fy0 - 60)) + int(_w * 1.25) + 26, int(_w * .8), 4)]
        if 1050 - _fx1 >= 210: _w = min(300, int(1030 - _fx1)); _spots += [(1050 - _w, max(300, int(_fy0 - 10)), _w, 6)]
        if not _spots and _fy0 - 150 - 12 >= 120:      # close-up speaker: tiles sit in the free band above the head instead
            _h0 = int(min(300, _fy0 - 150 - 12)); _w0 = int(_h0 * .8); _spots = [(40, 150, _w0, -6), (1040 - _w0, 150, _w0, 6)]
        for (_x, _y, _w, _r) in _spots[:3]:
            _n += 1; _im = _src[(_n - 1) % len(_src)]; _h = int(_w * 1.25) if _w * 1.25 < 600 and _y > 200 else int(_w * 1.25); _d = round(_he - _hs + .25, 2)
            els.append(f'<div id="tl{_n}" class="ctile clip" data-start="{round(_hs - .08, 2)}" data-duration="{_d}" data-track-index="{120 + _n}" style="left:{_x}px;top:{_y}px;width:{_w}px;height:{_h}px;rotate:{_r}deg"><img src="{_im}"></div>')
            js.append(f'tileCT("#tl{_n}",{round(_hs - .08, 2)},{_d},{_n % 2});')
if PG or NOIR or SC:      # the reference never shows a caption and a big phrase at the same moment
    _kw = [(float(m.group(1)), float(m.group(1)) + float(m.group(2))) for m in (re.search(r'data-start="([\d.]+)" data-duration="([\d.]+)"', x) for x in els if 'class="hero' in x) if m]
    CAPL = [c for c in CAPL if not any(min(c[1] + c[2], b_) - max(c[1], a_) > .15 for a_, b_ in _kw)]
if (a.draft or CAPS_ON) and not CAPL: warn("no transcript: captions are not available (work/transcript.json)")
caps += [f'<div id="{i}" class="cl clip" data-cap="1" data-label="{html.escape(t[:30], quote=True)}" data-start="{s0_}" data-duration="{d_}" data-track-index="29">{esc(t)}</div>' for i, s0_, d_, t in CAPL]

# ---------------- the realtor's own assets (pictures, GIFs, videos, music) dropped on the timeline
AS_HTML = []; ASSETS = []
for i, x in enumerate(ED.get("assets") or []):
    src = (P / str(x.get("file", ""))).resolve()
    if not src.is_file() or (P / "uploads" / "assets").resolve() not in src.parents: warn(f"asset '{x.get('name')}' is missing from uploads/assets - skipped"); continue
    (OUT / "assets/user").mkdir(parents=True, exist_ok=True); safe = re.sub(r"[^\w.\-]", "_", src.name); dst = OUT / "assets/user" / safe
    if not dst.exists() or dst.stat().st_size != src.stat().st_size: shutil.copy(src, dst)
    kind, aid, t_, d_ = x["kind"], x["id"], x["t"], x["d"]; ss_ = float(x.get("ss") or 0); rel = "assets/user/" + safe; vol = float(x.get("vol") or 0)
    if kind == "gif" and not a.draft:     # a render cannot seek a GIF: turn it into a looping video
        mp4 = OUT / "assets/user" / (pathlib.Path(safe).stem + f"_{aid}.mp4")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(src), "-t", str(d_), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=30", "-pix_fmt", "yuv420p", "-an", str(mp4)], capture_output=True, text=True)
        if r.returncode: warn(f"could not convert GIF '{x.get('name')}': {r.stderr[-150:]}"); continue
        rel = "assets/user/" + mp4.name; kind = "video"; vol = 0; ss_ = 0
    ov = " ov" if x.get("fit") == "overlay" else ""; lab = html.escape(("Video: " if kind == "video" else "Picture: ") + str(x.get("name", ""))[:24], quote=True)
    common = f'id="as_{aid}" class="clip" data-asset="{aid}" src="{rel}" data-start="{t_}" data-duration="{d_}" data-track-index="{50 + i}" data-volume="{vol}"' + (f' data-media-start="{ss_}"' if kind in ("audio", "video") else "")
    if kind == "audio": AS_HTML.append(f'<audio {common}></audio>')
    elif kind == "video": AS_HTML.append(f'<div class="asw{ov}" id="aw_{aid}" data-ed="media" data-label="{lab}"><video {common} playsinline {"data-has-audio=" + chr(34) + "true" + chr(34) if vol > 0 else "muted"}></video></div>')
    else: AS_HTML.append(f'<div class="asw{ov}" id="aw_{aid}" data-ed="media" data-label="{lab}"><img {common}></div>')
    ASSETS.append(x)
layers += AS_HTML
NTEXTS = []
for _i, _x in enumerate((ED.get("ntexts") or [])[:60]):
    NTEXTS.append(_x); els.append(f'<div id="nt_{_x["id"]}" class="hero front cw clip" {ded(1050, 110, 0, 0, _x["text"])} data-ntext="{_x["id"]}" data-start="{_x["t"]}" data-duration="{_x["d"]}" data-track-index="{80 + _i}" style="top:1050px;font-size:110px">{esc(_x["text"])}</div>')
SH_NAMES = {"rect": "Box", "tri": "Triangle", "circle": "Circle", "oval": "Oval"}; SHAPES = []
for i, x in enumerate(ED.get("shapes") or []):
    SHAPES.append(x); layers.append(f'<div class="shw" id="shw_{x["id"]}" data-ed="media" data-label="Shape: {SH_NAMES.get(x["shape"], "Shape")}"><div class="clip shp" id="shp_{x["id"]}" data-shape="{x["id"]}" data-start="{x["t"]}" data-duration="{x["d"]}" data-track-index="{70 + i}"></div></div>')

# ---------------- assets + html
def face(fam, path):
    if not path: return ""
    d = OUT / "assets/fonts"; d.mkdir(parents=True, exist_ok=True); shutil.copy(path, d / pathlib.Path(path).name)
    return f"@font-face{{font-family:'{fam}';src:url('assets/fonts/{pathlib.Path(path).name}');font-weight:100 900}}"
if MISSING:
    print("MISSING:"); [print(" -", m) for m in MISSING]; sys.exit(2)
for fn in ("aroll_full.mp4",) + (("cutout_hook.webm",) if HAS_CUT else ()):
    if not (W / fn).exists(): sys.exit(f"missing work/{fn}: run prep_reel.py first")
    if not (sc_assets / fn).exists() or (sc_assets / fn).stat().st_size != (W / fn).stat().st_size: shutil.copy(W / fn, sc_assets / fn)
_bgv = W / "aroll_bg.mp4"
if BP and HAS_CUT and not _bgv.exists(): subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("bp_background.py")), str(W)])
if BP and HAS_CUT and _bgv.exists(): shutil.copy(_bgv, sc_assets / "aroll_bg.mp4")      # one sharp copy of the person only (the cutout), no ghost
AROLL_SRC = bake("assets/aroll_bg.mp4" if (BP and HAS_CUT and _bgv.exists()) else "assets/aroll_full.mp4", "video"); CUT_SRC = bake("assets/cutout_hook.webm", "alpha") if HAS_CUT else ""
AROLL_FULL = bake("assets/aroll_full.mp4", "video")      # split-screen scenes show the speaker from the ORIGINAL clip (the full-frame layer may have the speaker painted out)
CSS = """
@FONTFACE@
:root{--accent:@ACC@;--accent2:@ACC2@;--fd:'@FD@',sans-serif;--fb:'Inter',sans-serif;--bgd:@BGD@}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:#000}
#root{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:var(--fb);color:#fff}
#aroll{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:1;transform-origin:50% 30%}
#cut{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:3}
.splitv{position:absolute;left:0;top:-270px;width:1080px;height:1920px;object-fit:cover}
.seam{position:absolute;left:0;top:956px;width:1080px;height:8px;background:var(--accent);box-shadow:0 0 20px var(--accent);z-index:10}
.mwin{position:absolute;left:0;top:0;width:1080px;overflow:hidden}.mwt{position:absolute;inset:0;transform-origin:50% 50%}
.mimg{position:absolute;left:0;top:0;width:1080px;height:960px;object-fit:cover}
.mimgf{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover}
.cont{object-fit:contain;padding:50px}.mimgf.cont{padding:160px 50px}
.gfx{position:absolute;left:0;width:1080px;overflow:hidden;background:var(--bgd)}
.blob{position:absolute;border-radius:50%;filter:blur(90px);opacity:.5;background:var(--accent)}
.b1{width:620px;height:620px;left:-120px;top:-120px}.b2{width:540px;height:540px;right:-140px;bottom:-100px;opacity:.32;background:var(--accent2)}
.gwrap{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
.gcard{width:900px;padding:56px 50px;border:4px solid var(--accent);border-radius:56px;background:linear-gradient(160deg,rgba(255,255,255,.09),rgba(255,255,255,.02));box-shadow:0 0 44px rgba(@ACCRGB@,.5),inset 0 0 44px rgba(@ACCRGB@,.14);display:flex;flex-direction:column;align-items:center;text-align:center;gap:18px}
.gl{font-family:var(--fd);font-weight:@BW@;font-size:46px;letter-spacing:.06em;text-transform:uppercase;color:var(--accent)}
.gv{font-family:var(--fd);font-weight:@BW@;line-height:1;color:#fff;text-shadow:0 0 30px var(--accent),0 0 8px var(--accent);white-space:nowrap}
.gs{font-size:46px;line-height:1.25;color:#e9efe6;font-weight:500}
.gr{display:flex;align-items:center;gap:26px;width:100%;text-align:left;font-size:54px;font-weight:600;line-height:1.15}.gr i{flex:none;width:30px;height:30px;border-radius:50%;background:var(--accent);box-shadow:0 0 18px var(--accent)}
.gcmp{display:flex;align-items:center;justify-content:center;gap:24px;width:100%}.gcol{display:flex;flex-direction:column;align-items:center;gap:12px;flex:1}.gcol .gl{font-size:38px}
.gvs{font-family:var(--fd);font-size:48px;color:var(--accent2);opacity:.9}
.gq{font-family:'@SEC@',serif;font-style:italic;font-weight:700;font-size:64px;line-height:1.2}
.bcap{position:absolute;left:60px;width:960px;text-align:center;z-index:12;font-family:var(--fd);font-size:60px;font-weight:@BW@;line-height:1.1;color:#07140d;background:var(--accent);border-radius:70px;padding:26px 20px;box-shadow:0 0 30px rgba(@ACCRGB@,.6)}
.hero{position:absolute;left:0;width:1080px;text-align:center;z-index:2;font-family:var(--fd);line-height:1;white-space:nowrap;font-weight:@BW@}
.front{z-index:12}
.small{position:absolute;z-index:12;font-weight:300;font-size:50px;letter-spacing:.02em;color:#fff;text-shadow:0 3px 16px rgba(0,0,0,.85)}
.cw{color:#fff;text-shadow:0 0 26px rgba(255,255,255,.45)}
.cA{color:var(--accent);text-shadow:0 0 34px var(--accent),0 0 8px var(--accent)}
.cB{color:var(--accent2);text-shadow:0 0 34px var(--accent2),0 0 8px var(--accent2)}
#flash{position:absolute;inset:0;background:#fff;z-index:30;opacity:0}
.cl{position:absolute;left:60px;width:960px;top:var(--capy,1540px);margin:var(--capdy,0px) 0 0 var(--capdx,0px);text-align:center;z-index:13;font-family:var(--fd);font-weight:@BW@;font-size:var(--capfs,64px);line-height:1.15;color:#fff;text-shadow:0 4px 18px #000c,0 0 4px #000;opacity:0}
#root.capon .cl{opacity:1}.cap-accent .cl{color:var(--accent)}.cap-pill .cl{left:90px;width:900px;background:var(--accent);color:#07140d;border-radius:46px;padding:14px 26px;text-shadow:none}
.rr-hide{opacity:0!important}
.fxu{display:inline-block;white-space:pre}
.shw{position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:8;transform-origin:50% 50%;pointer-events:none}.shp{position:absolute;left:50%;top:50%;pointer-events:auto}
.asw{position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:8;transform-origin:50% 50%;pointer-events:none}.asw>*{pointer-events:auto}
.asw>img,.asw>video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.asw.ov>img,.asw.ov>video{inset:auto;left:162px;top:288px;width:756px;height:1344px;object-fit:contain}
"""
if NP: CSS += """
#bloom{background:radial-gradient(circle at 50% 38%,#fff 0%,#ffe2b0 30%,rgba(255,138,40,.95) 100%)}
#swoosh{position:absolute;left:0;top:1560px;width:1080px;height:300px;z-index:1;pointer-events:none;overflow:visible}
#swoosh path{fill:none;stroke:var(--accent);stroke-width:11;stroke-linecap:round;filter:drop-shadow(0 0 16px var(--accent)) drop-shadow(0 0 4px var(--accent));opacity:0}
#chap{position:absolute;left:60px;top:150px;z-index:14;height:74px;min-width:150px;padding:0 30px;border-radius:40px;background:rgba(20,26,20,.55);border:2px solid rgba(255,255,255,.28);color:#fff;font-family:var(--fd);font-weight:@BW@;font-size:42px;letter-spacing:.08em;display:flex;align-items:center;justify-content:center;opacity:0;box-shadow:0 8px 30px rgba(0,0,0,.4)}
#chap i{width:14px;height:14px;border-radius:50%;background:var(--accent);box-shadow:0 0 14px var(--accent);margin-right:18px;flex:none}
#chap .cn{position:absolute;opacity:0;left:62px}#chap b{opacity:0;font-weight:inherit;visibility:hidden}
.hero.front{color:#e4ff2a;font-weight:900;text-shadow:0 0 34px rgba(228,255,42,.7),0 0 10px rgba(228,255,42,.8),0 4px 20px rgba(0,0,0,.6)}
.small{color:#fff;font-style:normal;font-weight:500;font-size:46px;text-shadow:0 3px 16px rgba(0,0,0,.8)}
.hero.front{text-align:left!important}.small{left:74px!important}
.nptile{position:absolute;z-index:14;width:124px;height:124px;border-radius:30px;opacity:0;background:linear-gradient(160deg,rgba(150,255,90,.75),rgba(30,120,40,.75));border:2px solid rgba(220,255,170,.8);box-shadow:0 0 30px rgba(140,255,80,.55),inset 0 0 22px rgba(255,255,255,.25);display:flex;align-items:center;justify-content:center;color:#fff;font-size:62px;font-family:var(--fd)}
"""
import style_art as SA0
CSS += SA0.css(STYLE)
CSS += CAPCSS + GFXCSS
if BP:      # Behind the Person: speaker + camera layer sit lower; the freed strip at the top is filled with the background colour and blends into the footage
    _fill = "#000"
    try:
        _px = subprocess.run(["ffmpeg", "-v", "error", "-i", str(_bgv), "-frames:v", "1", "-vf", "crop=2:2:2:2,scale=1:1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
        if len(_px) >= 3: _fill = "#%02x%02x%02x" % tuple(_px[:3])
    except Exception: pass
    CSS += ("#root{background:" + _fill + "}#aroll,#cut{top:" + str(BP_DY) + "px}"
            "#aroll{-webkit-mask-image:linear-gradient(to bottom,transparent 0,#000 " + str(round(BP_DY * 1.1)) + "px);mask-image:linear-gradient(to bottom,transparent 0,#000 " + str(round(BP_DY * 1.1)) + "px)}")
if STYLE == "cleantypo": CSS += """.hero.front{text-align:right!important;font-weight:300!important;letter-spacing:.01em;color:#fff;text-shadow:none!important;padding-bottom:.14em!important;background:linear-gradient(var(--accent),var(--accent)) no-repeat right 70px bottom/34% 5px}
.small{left:auto!important;right:74px;font-family:var(--sec);font-style:italic;font-weight:400;font-size:44px;text-transform:none;opacity:.9}
.cw,.cA,.cB{font-weight:300;text-transform:lowercase;text-shadow:none;letter-spacing:.01em}
"""
if SC: CSS += """
.gfx{background:radial-gradient(circle at 30% 18%,#f7f2e9,#e5dccd);color:#2a241d}
.blob{filter:blur(80px);opacity:.6;background:#fff}.b2{background:#f2c88f;opacity:.45}
.gcard{border:0;background:rgba(255,255,255,.6);box-shadow:0 34px 90px rgba(70,50,20,.2);border-radius:44px}
.gl{color:#8a6a3a}.gv{color:#2a241d;text-shadow:none}.gs{color:#4a4036}.gr{color:#2a241d}.gr i{box-shadow:none}.gvs{color:#8a6a3a}.gq{color:#2a241d}
.cA{text-shadow:0 3px 18px rgba(0,0,0,.45)}.cB{text-shadow:0 3px 18px rgba(0,0,0,.45)}.cw{text-shadow:0 3px 18px rgba(0,0,0,.45)}
.bcap{background:#f4efe6;color:#2a241d;box-shadow:0 10px 34px rgba(0,0,0,.28)}
.seam{height:4px;background:rgba(255,248,235,.85);box-shadow:0 0 22px rgba(255,236,200,.8)}
.gnum{position:absolute;left:0;width:1080px;top:150px;text-align:center;font-family:var(--fd);font-weight:900;font-size:520px;line-height:1;color:rgba(70,55,35,.18);z-index:0}
.gbars b{position:absolute;height:44px;border-radius:6px;box-shadow:0 8px 18px rgba(0,0,0,.18);z-index:0}
.gbars{position:absolute;left:0;top:0;width:1080px;height:100%;pointer-events:none}
.gtiles{position:absolute;left:0;width:1080px;bottom:90px;display:flex;justify-content:center;gap:38px;pointer-events:none;z-index:2}
.gtiles i{width:150px;height:150px;border-radius:30px;background:linear-gradient(180deg,#ff9d2b,#f07a0c);color:#fff;font-style:normal;font-size:74px;display:flex;align-items:center;justify-content:center;box-shadow:0 14px 28px rgba(160,70,0,.35)}
.hero.front{color:#f6a21e;font-weight:800;text-shadow:0 4px 22px rgba(0,0,0,.6)}
.small{color:#fff;font-family:var(--sec);font-style:italic;font-weight:400;font-size:58px;text-transform:none;letter-spacing:.01em;text-shadow:0 3px 18px rgba(0,0,0,.7)}
#root .cl{font-weight:600;letter-spacing:0;text-shadow:0 2px 14px rgba(0,0,0,.9)}
"""
CSS += """
#bloom{position:absolute;inset:0;z-index:29;opacity:0;background:radial-gradient(circle at 50% 42%,#fff 0%,#fff4e0 45%,rgba(255,236,200,.9) 100%)}
#leak{position:absolute;top:0;left:-1080px;width:3240px;height:1920px;z-index:28;opacity:0;mix-blend-mode:screen;background:linear-gradient(100deg,rgba(255,140,50,0) 28%,rgba(255,176,96,.8) 42%,rgba(255,255,255,.95) 50%,rgba(255,170,90,.65) 58%,rgba(255,110,40,0) 72%);filter:blur(30px)}
"""
if NP: CSS += "#bloom{background:radial-gradient(circle at 50% 38%,#fff 0%,#ffe2b0 30%,rgba(255,138,40,.95) 100%)}\n"
if NEW: CSS += SP.CSS[STYLE] + SP.BLOOM[STYLE]
for k_, v_ in {"@FONTFACE@": face(FAMILY, DFILE) + face(SECOND, SFILE), "@ACCRGB@": f"{ar},{ag},{ab}", "@ACC2@": ACC2, "@ACC@": ACC, "@FD@": FAMILY, "@SEC@": SECOND, "@BW@": str(BW), "@BGD@": BGD}.items(): CSS = CSS.replace(k_, v_)
JS = """
const E0=@E@;
let tl=null,CUR=E0,LASTT=0,FXDIRTY=false;
function TM(id,t,d){const o=((CUR&&CUR.timing)||{})[id.replace("#","")];return o?[o.t,o.d]:[t,d]}
const STY=@STY@;
function conn(id,t){
  const o={immediateRender:false};
  if(STY==="neonpulse")tl.fromTo(id,{opacity:0,x:-120},{opacity:1,x:0,duration:.22,ease:"power3.out",...o},t);
  else if(STY==="studiocut")tl.fromTo(id,{opacity:0,y:26,filter:"blur(8px)"},{opacity:1,y:0,filter:"blur(0px)",duration:.45,ease:"power2.out",...o},t);
  else if(STY==="podcastgold")tl.fromTo(id,{opacity:0},{opacity:1,duration:.8,ease:"sine.out",...o},t);
  else if(STY==="noirdoc")tl.from(id,{opacity:0,letterSpacing:".9em",duration:.9,ease:"power2.out",...o},t);
  else if(STY==="violetpop")tl.fromTo(id,{opacity:0,scale:.5},{opacity:1,scale:1,duration:.4,ease:"back.out(3)",...o},t);
  else if(STY==="cyantour")tl.fromTo(id,{opacity:0,y:40,filter:"blur(10px)"},{opacity:1,y:0,filter:"blur(0px)",duration:.3,ease:"power3.out",...o},t);
  else if(STY==="trailer")tl.fromTo(id,{opacity:0,filter:"blur(14px)"},{opacity:1,filter:"blur(0px)",duration:1,ease:"power1.out",...o},t);
  else if(STY==="toon")tl.fromTo(id,{opacity:0,scale:.3,y:60},{opacity:1,scale:1,y:0,duration:.5,ease:"back.out(3)",...o},t);
  else if(STY==="pinkpop"||STY==="pixelband")tl.fromTo(id,{opacity:0,x:-34,y:16},{opacity:1,x:0,y:0,duration:.26,ease:"power3.out",...o},t);
  else if(STY==="arcade")tl.fromTo(id,{opacity:0,x:-30},{opacity:1,x:0,duration:.3,ease:"steps(4)",...o},t);
  else if(STY==="cleantypo")tl.fromTo(id,{opacity:0,x:60},{opacity:1,x:0,duration:.5,ease:"power2.out",...o},t);
  else tl.fromTo(id,{opacity:0,y:14},{opacity:1,y:0,duration:.12,ease:"power2.out"},t);}
function hero(id,t,rot,d){
  [t,d]=TM(id,t,d);
  const o={immediateRender:false},hold=Math.max(.1,d-.22);
  if(STY==="neonpulse"){tl.fromTo(id,{opacity:0,x:-340,skewX:-22},{opacity:1,x:0,skewX:0,duration:.26,ease:"power4.out",...o},t);
    [[.3,.5],[.36,1],[.44,.65],[.5,1]].forEach(a=>tl.set(id,{opacity:a[1]},t+a[0]));tl.to(id,{x:14,duration:hold,ease:"none",...o},t+.3);return}
  if(STY==="studiocut"){tl.fromTo(id,{clipPath:"inset(-30% -10% 105% -10%)",y:60,opacity:1},{clipPath:"inset(-30% -10% -30% -10%)",y:0,duration:.5,ease:"power3.out",...o},t);tl.to(id,{scale:1.03,duration:hold,ease:"none",...o},t+.5);return}
  if(STY==="violetpop"){tl.fromTo(id,{opacity:0,scale:0,rotation:-10},{opacity:1,scale:1,rotation:0,duration:.7,ease:"elastic.out(1,.42)",...o},t);tl.to(id,{y:-10,duration:hold,ease:"sine.inOut",...o},t+.7);return}
  if(STY==="podcastgold"){tl.fromTo(id,{opacity:0,y:26,filter:"blur(12px)"},{opacity:1,y:0,filter:"blur(0px)",duration:.95,ease:"sine.out",...o},t);tl.to(id,{y:-16,duration:hold,ease:"none",...o},t+.95);return}
  if(STY.indexOf("bp_")===0){const k=STY.slice(3),B={sunburst:"bounce",retrocut:"steps",limeswipe:"slide",signal:"flicker",sprayline:"spray",goldenhour:"rise",crimson:"rise",kumar:"drop",ghostline:"slam",monument:"slam",sticker:"bounce",soundwave:"bounce",gatekeep:"tilt",calligraph:"rise",deepfocus:"depth",eclipse:"drop",tallbevel:"grow",tailored:"rise",purplestack:"slide",limedepth:"slide",pastelfisheye:"rise"}[k]||"pop";
    if(B==="bounce")tl.fromTo(id,{opacity:0,y:-260,scaleY:.7},{opacity:1,y:0,scaleY:1,duration:.7,ease:"bounce.out",...o},t);
    else if(B==="steps")tl.fromTo(id,{opacity:0,x:-80},{opacity:1,x:0,duration:.35,ease:"steps(5)",...o},t);
    else if(B==="slide")tl.fromTo(id,{opacity:0,x:-1100},{opacity:1,x:0,duration:.45,ease:"power4.out",...o},t);
    else if(B==="flicker"){tl.fromTo(id,{opacity:0},{opacity:1,duration:.05,...o},t);tl.to(id,{opacity:.3,duration:.05,...o},t+.12);tl.to(id,{opacity:1,duration:.05,...o},t+.2)}
    else if(B==="spray")tl.fromTo(id,{opacity:0,filter:"blur(24px)",scale:1.25},{opacity:1,filter:"blur(0px)",scale:1,duration:.55,ease:"power2.out",...o},t);
    else if(B==="rise")tl.fromTo(id,{opacity:0,y:90,filter:"blur(10px)"},{opacity:1,y:0,filter:"blur(0px)",duration:.7,ease:"power3.out",...o},t);
    else if(B==="drop")tl.fromTo(id,{opacity:0,y:-300},{opacity:1,y:0,duration:.5,ease:"power4.in",...o},t);
    else if(B==="slam")tl.fromTo(id,{opacity:0,scale:2.2},{opacity:1,scale:1,duration:.28,ease:"power4.in",...o},t);
    else if(B==="tilt")tl.fromTo(id,{opacity:0,rotation:-18,scale:.6},{opacity:1,rotation:-6,scale:1,duration:.6,ease:"back.out(2)",...o},t);
    else if(B==="depth")tl.fromTo(id,{opacity:0,scale:.5,z:-400},{opacity:1,scale:1,z:0,duration:.8,ease:"power3.out",...o},t);
    else if(B==="grow")tl.fromTo(id,{opacity:0,scaleY:.2},{opacity:1,scaleY:1,duration:.6,ease:"power3.out",...o},t);
    else tl.fromTo(id,{opacity:0,scale:.4},{opacity:1,scale:1,duration:.45,ease:"back.out(2.4)",...o},t);
    tl.to(id,{scale:1.04,duration:hold,ease:"none",...o},t+.8);return}
  if(STY==="trailer"){tl.fromTo(id,{opacity:0,filter:"blur(18px)",letterSpacing:".6em"},{opacity:1,filter:"blur(0px)",letterSpacing:".28em",duration:1.3,ease:"power2.out",...o},t);return}
  if(STY==="toon"){tl.fromTo(id,{opacity:0,scale:.2,rotation:-12,y:80},{opacity:1,scale:1,rotation:-3,y:0,duration:.7,ease:"elastic.out(1,.45)",...o},t);tl.to(id,{rotation:3,y:-12,duration:hold,ease:"sine.inOut",...o},t+.7);return}
  if(STY==="pinkpop"||STY==="pixelband"){tl.fromTo(id,{opacity:0,y:46,scale:.6,transformOrigin:(STY==="pixelband"?"50% 100%":"0% 100%")},{opacity:1,y:0,scale:1,duration:.3,ease:"back.out(2.6)",...o},t);tl.to(id,{y:-6,duration:hold,ease:"sine.inOut",...o},t+.3);return}
  if(STY==="lemo_swiss"){tl.fromTo(id,{clipPath:"inset(0 0 100% 0)",y:70,opacity:1},{clipPath:"inset(-20% -10% -20% -10%)",y:0,duration:.34,ease:"power4.inOut",...o},t);return}
  if(STY==="lemo_keynote"){tl.fromTo(id,{opacity:0,y:34,filter:"blur(10px)"},{opacity:1,y:0,filter:"blur(0px)",duration:.3,ease:"expo.out",...o},t);tl.to(id,{y:-8,duration:hold,ease:"none",...o},t+.3);return}
  if(STY==="lemo_deco"){tl.fromTo(id,{clipPath:"inset(0 50% 0 50%)",opacity:1},{clipPath:"inset(-20% -10% -20% -10%)",duration:.5,ease:"power2.inOut",...o},t);tl.to(id,{scale:1.03,duration:hold,ease:"none",...o},t+.5);return}
  if(STY==="lemo_pop"){tl.fromTo(id,{opacity:0,scale:1.9,rotation:-5},{opacity:1,scale:1,rotation:-2,duration:.22,ease:"power4.in",...o},t);tl.to(id,{rotation:-1,duration:hold,ease:"sine.inOut",...o},t+.22);return}
  if(STY==="lemo_riso"){tl.fromTo(id,{clipPath:"inset(0 100% 0 0)",opacity:1},{clipPath:"inset(-20% -10% -20% -10%)",duration:.3,ease:"power2.out",...o},t);tl.to(id,{x:8,duration:hold,ease:"none",...o},t+.3);return}
  if(STY==="arcade"){tl.fromTo(id,{opacity:0,y:-120},{opacity:1,y:0,duration:.45,ease:"steps(6)",...o},t);tl.to(id,{y:6,duration:hold,ease:"steps(2)",...o},t+.45);return}
  if(STY==="noirdoc"){tl.from(id,{opacity:0,letterSpacing:".75em",duration:1.1,ease:"power2.out",...o},t);return}
  if(STY==="cleantypo"){tl.fromTo(id,{opacity:0,y:-50,scaleY:1.5},{opacity:1,y:0,scaleY:1,duration:.4,ease:"power3.out",...o},t);tl.to(id,{y:8,duration:hold,ease:"none",...o},t+.4);return}
  tl.fromTo(id,{opacity:0,scale:1.45,y:22,filter:"blur(14px)",rotate:rot*2},{opacity:1,scale:1,y:0,filter:"blur(0px)",rotate:rot,duration:.16,ease:"power4.out"},t);
  tl.to(id,{scale:1.04,duration:Math.max(.1,d-.22),ease:"none"},t+.16);
}
function heroCT(id,t,rot,d){
  [t,d]=TM(id,t,d);
  tl.fromTo(id,{opacity:0,scale:1.5,y:30,transformPerspective:900,rotationY:-72,rotationX:24},{opacity:1,scale:1,y:0,rotationY:-13,rotationX:6,duration:.3,ease:"power4.out",immediateRender:false},t);
  tl.to(id,{rotationY:13,rotationX:-4,scale:1.05,duration:Math.max(.1,d-.34),ease:"sine.inOut",immediateRender:false},t+.3);
}
function tileCT(id,t,d,k){
  tl.fromTo(id,{opacity:0,scale:.4,y:50},{opacity:1,scale:1,y:0,duration:.38,ease:"back.out(2)",immediateRender:false},t);
  tl.to(id,{y:k?-18:18,duration:Math.max(.2,d-.4),ease:"sine.inOut",immediateRender:false},t+.38);
  tl.to(id,{opacity:0,scale:.85,duration:.16,ease:"power2.in",immediateRender:false},t+d-.16);
}
function scdeco(k,t,d){
  tl.fromTo("#gb"+k+" b",{x:function(i){return i%2?700:-700},opacity:0},{x:0,opacity:1,duration:.5,ease:"power3.out",stagger:.09,immediateRender:false},t+.15);
  tl.fromTo("#gt"+k+" i",{scale:0,opacity:0},{scale:1,opacity:1,duration:.35,ease:"back.out(2.4)",stagger:.12,immediateRender:false},t+.55);
}
function pop(id,t){t=TM(id,t,0)[0];tl.fromTo(id,{opacity:0,scale:.6,y:30},{opacity:1,scale:1,y:0,duration:.35,ease:"back.out(2.2)"},t);}
function gfxin(k,t,d){
  tl.fromTo("#g"+k,{opacity:0},{opacity:1,duration:.2,ease:"power2.out"},t);
  tl.fromTo("#g"+k+"a",{x:-120,y:-60},{x:140,y:80,duration:d,ease:"sine.inOut"},t);
  tl.fromTo("#g"+k+"b",{x:120,y:90},{x:-110,y:-70,duration:d,ease:"sine.inOut"},t);
  tl.fromTo("#gc"+k,{scale:.86,opacity:0,y:40},{scale:1,opacity:1,y:0,duration:.45,ease:"back.out(1.6)"},t+.05);
  if(STY==="pixelband"||STY.indexOf("lemo_")===0)tl.to("#gc"+k,{scale:1.07,duration:d,ease:"none"},t+.5);
  tl.fromTo("#gc"+k+" .gi",{opacity:0,y:26},{opacity:1,y:0,duration:.3,ease:"power3.out",stagger:.14},t+.3);
  tl.to("#gc"+k,{scale:1.03,duration:Math.max(.2,d-.6),ease:"none"},t+.55);
}
/* realtor edits (edits.json): position/size of text and photos, zoom blocks, colour look. Same code runs in the Edit tab and in the render. */
function syncAssets(E){
  const root=document.getElementById("root"),A=E.assets||[],want=new Set(A.map(a=>a.id));
  document.querySelectorAll("[data-asset]").forEach(el=>{if(!want.has(el.dataset.asset))(el.closest(".asw")||el).remove()});
  A.forEach((a,i)=>{let el=document.getElementById("as_"+a.id);
    if(!el){const tag=a.kind==="audio"?"audio":a.kind==="video"?"video":"img";el=document.createElement(tag);el.id="as_"+a.id;el.className="clip";el.src="/uploads/assets/"+encodeURIComponent(a.file.split("/").pop());el.dataset.asset=a.id;el.dataset.trackIndex=50+i;
      if(tag==="video"){el.muted=true;el.playsInline=true;el.dataset.mediaStart=0}
      if(tag==="audio")root.insertBefore(el,document.getElementById("flash"));
      else{const w=document.createElement("div");w.className="asw";w.id="aw_"+a.id;w.dataset.ed="media";w.dataset.label=(a.kind==="video"?"Video: ":"Picture: ")+(a.name||"").slice(0,24);w.appendChild(el);root.insertBefore(w,document.getElementById("flash"))}}
    el.dataset.start=a.t;el.dataset.duration=a.d;el.dataset.volume=a.vol||0;if(a.kind==="video"||a.kind==="audio")el.dataset.mediaStart=a.ss||0;
    const w=document.getElementById("aw_"+a.id);if(w)w.classList.toggle("ov",a.fit==="overlay");});
}
function shapeSVG(s){const w=+s.w,h=+s.h,c=s.color||"#e3f23c",m=Math.min(w,h)/2,r=m*Math.max(0,Math.min(100,+s.round||0))/100;let b;
  if(s.shape==="circle"||s.shape==="oval")b='<ellipse cx="'+w/2+'" cy="'+h/2+'" rx="'+w/2+'" ry="'+h/2+'" fill="'+c+'"/>';
  else if(s.shape==="tri")b='<polygon points="'+[[w/2,r],[w-r,h-r],[r,h-r]].map(p=>p.join(",")).join(" ")+'" fill="'+c+'" stroke="'+c+'" stroke-width="'+(2*r)+'" stroke-linejoin="round"/>';
  else b='<rect width="'+w+'" height="'+h+'" rx="'+r+'" ry="'+r+'" fill="'+c+'"/>';
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" style="display:block;overflow:visible">'+b+'</svg>'}
const SHN={rect:"Box",tri:"Triangle",circle:"Circle",oval:"Oval"};
function syncShapes(E){
  const root=document.getElementById("root"),A=E.shapes||[],want=new Set(A.map(a=>a.id));
  document.querySelectorAll("[data-shape]").forEach(el=>{if(!want.has(el.dataset.shape))(el.closest(".shw")||el).remove()});
  A.forEach((s,i)=>{let el=document.getElementById("shp_"+s.id);
    if(!el){const w=document.createElement("div");w.className="shw";w.id="shw_"+s.id;w.dataset.ed="media";w.dataset.label="Shape: "+SHN[s.shape];
      el=document.createElement("div");el.id="shp_"+s.id;el.className="clip shp";el.dataset.shape=s.id;el.dataset.trackIndex=70+i;w.appendChild(el);root.insertBefore(w,document.getElementById("flash"))}
    el.dataset.start=s.t;el.dataset.duration=s.d;el.style.width=s.w+"px";el.style.height=s.h+"px";el.style.marginLeft=(-s.w/2)+"px";el.style.marginTop=(-s.h/2)+"px";
    const h=shapeSVG(s);if(el.dataset.svg!==h){el.dataset.svg=h;el.innerHTML=h}});
}
const FXU={alpha:"letter",flicker:"letter",rainbow:"letter",sweep:"letter",wordblink:"word",bottomup:"word",fadeupout:"word",opacity:"word",smooth:"word",lift:"word"};
function fxHTML(tx,mode){const NL=String.fromCharCode(10),e=s=>s.replace(/&/g,"&amp;").replace(/</g,"&lt;");let h="";
  if(mode==="letter"){for(const ch of tx){h+=ch===NL?"<br>":ch===" "?" ":'<span class="fxu">'+e(ch)+"</span>"}}
  else{tx.split(NL).forEach((ln,i)=>{if(i)h+="<br>";h+=ln.split(" ").map(w=>w?'<span class="fxu">'+e(w)+"</span>":"").join(" ")})}
  return h}
function syncTexts(E){
  const root=document.getElementById("root"),A=E.ntexts||[],want=new Set(A.map(a=>a.id));
  document.querySelectorAll("[data-ntext]").forEach(el=>{if(!want.has(el.dataset.ntext))el.remove()});
  A.forEach((n,i)=>{let el=document.getElementById("nt_"+n.id);
    if(!el){el=document.createElement("div");el.id="nt_"+n.id;el.className="hero front cw clip";el.dataset.ntext=n.id;el.dataset.ed="text";el.dataset.top=1050;el.dataset.fs=110;el.dataset.k=0;el.dataset.left=0;el.dataset.trackIndex=80+i;
      el.style.top="1050px";el.style.fontSize="110px";el.textContent=n.text;root.insertBefore(el,document.getElementById("flash"))}
    el.dataset.label=n.text;el.dataset.o=n.text;el.dataset.s0=n.t;el.dataset.d0=n.d;el.dataset.start=n.t;el.dataset.duration=n.d});
}
function applyStyles(E){
  syncAssets(E);syncShapes(E);syncTexts(E);
  const root=document.getElementById("root"),c=E.captions||{};
  root.classList.toggle("capon",!!c.on);["white","accent","pill"].forEach(k=>root.classList.toggle("cap-"+k,(c.color||"white")===k));
  root.style.setProperty("--capy",({top:160,lower:1380,bottom:1540}[c.pos||"bottom"])+"px");root.style.setProperty("--capfs",(c.size||64)+"px");root.style.setProperty("--capdx",(c.dx||0)+"px");root.style.setProperty("--capdy",(c.dy||0)+"px");
  document.querySelectorAll("[data-ed],[data-cap]").forEach(el=>{
    const d=el.dataset;
    if(d.ed==="text"||d.cap){if(d.o===undefined){d.o=el.textContent;d.s0=d.start;d.d0=d.duration}
      let tx=(E.txt&&E.txt[el.id]!==undefined)?E.txt[el.id]:d.o;const ts=(E.tstyle&&E.tstyle[el.id])||{};
      if(ts.tc==="up"||(!ts.tc&&!@PG@&&!@SC@&&!@LC@&&el.classList.contains("hero")))tx=tx.toUpperCase();else if(ts.tc==="low")tx=tx.toLowerCase();else if(ts.tc==="title")tx=tx.toLowerCase().split(" ").map(w=>w.charAt(0).toUpperCase()+w.slice(1)).join(" ");
      if(ts.ln>1&&tx.indexOf(String.fromCharCode(10))<0){const wd=tx.split(" ").filter(Boolean),n=Math.min(ts.ln,wd.length);if(n>1){let best=null;const rec=(i,k,cur)=>{if(k==n-1){const L=cur.concat([wd.slice(i).join(" ")]),m=Math.max(...L.map(x=>x.length));if(!best||m<best.m)best={m,L};return}for(let j=i+1;j<=wd.length-(n-1-k);j++)rec(j,k+1,cur.concat([wd.slice(i,j).join(" ")]))};rec(0,0,[]);if(best)tx=best.L.join(String.fromCharCode(10))}}
      if(!(E.fx&&E.fx[el.id])&&el.textContent!==tx)el.textContent=tx;
      if(el.dataset.t!==undefined)el.dataset.t=tx;
      el.style.rotate=ts.rot?ts.rot+"deg":"";el.style.letterSpacing=ts.ls?ts.ls+"px":"";el.style.lineHeight=ts.lh?String(ts.lh):"";el.style.whiteSpace=tx.indexOf(String.fromCharCode(10))>=0?"pre":"";
      if(el.classList.contains("hero")){el.style.boxSizing="border-box";el.style.padding="0 70px";if(!el.style.whiteSpace){el.style.whiteSpace="nowrap";if(el.scrollWidth>1082)el.style.whiteSpace="normal"}}
      el.style.color=ts.col||"";
      el.style.textShadow=({none:"none",glow:"0 0 12px currentColor,0 0 30px currentColor",deep:"0 0 6px currentColor,0 0 16px currentColor,0 0 34px currentColor,0 0 70px currentColor,0 0 120px currentColor"})[ts.gl]||"";
      {const fxd=E.fx&&E.fx[el.id],mode=fxd?(FXU[fxd.type]||"word"):"";
       if((d.fxm||"")!==mode||(mode&&d.fxt!==tx)){d.fxm=mode;d.fxt=tx;FXDIRTY=true;if(mode)el.innerHTML=fxHTML(tx,mode);else el.textContent=tx}}
      const tm=E.timing&&E.timing[el.id];d.start=tm?tm.t:d.s0;d.duration=tm?tm.d:d.d0;el.classList.toggle("rr-hide",!!(E.hidden&&E.hidden[el.id]));}
    if(!d.ed)return;
    const o=(E.el&&E.el[el.id])||{},dx=o.dx||0,dy=o.dy||0,sc=o.sc||1;
    if(d.ed==="roll"){const W=1080*sc,H=1920*sc,css={left:(dx-(W-1080)/2)+"px",top:(dy+@BPDY@-(H-1920)/2)+"px",width:W+"px",height:H+"px"};   // left/top/size, never transform: GSAP owns the zoom transform
      [el,document.getElementById("cut")].forEach(t=>t&&Object.assign(t.style,css));return}
    if(d.ed==="text"){const fs0=+d.fs,k=+d.k,top0=+d.top,l0=+d.left,fs=fs0*sc;
      el.style.fontSize=fs.toFixed(1)+"px";el.style.top=(top0+fs0*k-fs*k+dy).toFixed(1)+"px";el.style.left=(l0+dx).toFixed(1)+"px";}
    else if(E.kf&&E.kf[el.id]&&E.kf[el.id].length){}   // keyframed: the timeline owns this element's position, scale and opacity
    else el.style.transform=(dx||dy||sc!==1)?"translate("+dx+"px,"+dy+"px) scale("+sc+")":"";
  });
}
function applyGrade(E){
  const g=E.previewGrade?E.grade:null;   // a render has the look baked into its footage; only the Edit tab previews it live
  const f=g?"brightness("+(Math.pow(2,g.exposure||0)*(1+2*(g.brightness||0))).toFixed(4)+") contrast("+(g.contrast==null?1:g.contrast)+") saturate("+(g.saturation==null?1:g.saturation)+") hue-rotate("+(g.hue||0)+"deg)":"";
  document.querySelectorAll("#aroll,#cut,.splitv,.mwt>video,.mwt>img").forEach(e=>{e.style.filter=f});
}
function buildTL(E){
  if(tl){tl.kill();gsap.set("#root *",{clearProps:"transform,opacity,filter,scale,rotation,x,y,xPercent,yPercent"});gsap.set("#root .fxu",{clearProps:"all"});}
  CUR=E;applyStyles(E);FXDIRTY=false;
  tl=gsap.timeline({paused:true});
  tl.set("#flash",{opacity:0},0);
  const BL=@BL@;
  @FLASH@.forEach(t=>{const LW={lemo_keynote:["inset(38% 34% 38% 34% round 44px)","inset(0% 0% 0% 0% round 0px)","inset(38% 34% 38% 34% round 44px)",.22,"expo.inOut"],lemo_swiss:["inset(0 100% 0 0)","inset(0 0% 0 0)","inset(0 0 0 100%)",.24,"power4.inOut"],lemo_deco:["inset(0 50% 0 50%)","inset(0 0% 0 0%)","inset(0 50% 0 50%)",.24,"power2.inOut"],lemo_pop:["inset(100% 0 0 0)","inset(0% 0 0 0)","inset(0 0 100% 0)",.22,"power3.in"],lemo_riso:["circle(0% at 50% 62%)","circle(85% at 50% 62%)","inset(0 0 0 100%)",.28,"power2.inOut"]}[STY];if(LW){const T=LW[3];tl.set("#bloom",{opacity:1,clipPath:LW[0]},Math.max(0,t-T));tl.to("#bloom",{clipPath:LW[1],duration:T,ease:LW[4]},Math.max(0,t-T));tl.to("#bloom",{clipPath:LW[2],duration:T+.04,ease:LW[4]},t);tl.set("#bloom",{opacity:0},t+T+.05)}else if(STY==="pixelband"){tl.set("#bloom",{opacity:1,clipPath:"inset(0 100% 0 0)"},Math.max(0,t-.26));tl.to("#bloom",{clipPath:"inset(0 0% 0 0)",duration:.24,ease:"steps(7)"},Math.max(0,t-.26));tl.to("#bloom",{clipPath:"inset(0 0 0 100%)",duration:.26,ease:"steps(7)"},t);tl.set("#bloom",{opacity:0},t+.27)}else if(@BLOOM@){tl.fromTo("#bloom",{opacity:0},{opacity:1,duration:BL[0],ease:"power2.in"},Math.max(0,t-BL[0]-.02));tl.to("#bloom",{opacity:0,duration:BL[1],ease:"power2.out"},t+.04)}else{tl.to("#flash",{opacity:.5,duration:.06,ease:"power1.out"},Math.max(0,t-.04));tl.to("#flash",{opacity:0,duration:.2,ease:"power2.in"},t+.02)}});
  tl.set("#bloom",{opacity:0},0);tl.set("#leak",{x:-300,opacity:0},0);
  if(@NP@){const FL=[0].concat(@FLASH@);tl.set("#chap .cn",{opacity:0},0);tl.set("#swoosh path",{opacity:0},0);
    FL.forEach((t,i)=>{tl.set("#chap .cn:nth-of-type("+(i+1)+")",{opacity:1},t);if(i+1<FL.length)tl.set("#chap .cn:nth-of-type("+(i+1)+")",{opacity:0},FL[i+1]);
      tl.fromTo("#swoosh path",{strokeDashoffset:1700,opacity:1},{strokeDashoffset:0,duration:.85,ease:"power2.out",immediateRender:false},t+.12);tl.to("#swoosh path",{opacity:0,duration:.5,ease:"power1.in"},t+2.4)});
    tl.fromTo("#chap",{opacity:0,y:-24},{opacity:1,y:0,duration:.4,ease:"power2.out",immediateRender:false},.3);
    document.querySelectorAll(".nptile").forEach(el=>{const t=+el.dataset.t0,j=+el.dataset.j;tl.set(el,{opacity:0},0);tl.fromTo(el,{opacity:0,scale:0,x:-30},{opacity:1,scale:1,x:0,duration:.34,ease:"back.out(2.2)",immediateRender:false},t+j*.13);tl.to(el,{opacity:0,scale:.6,duration:.22,ease:"power2.in",immediateRender:false},t+2.3+j*.05)});
  }
  @STYLEJS@
  if(@SC@){tl.to("#leak",{opacity:.95,duration:.18,ease:"power1.out"},0);tl.to("#leak",{x:1700,duration:1.05,ease:"power1.inOut"},0);tl.to("#leak",{opacity:0,duration:.5,ease:"power1.in"},.5)}
@JS@
  const ZT=document.getElementById("cut")?"#aroll,#cut":"#aroll";
  (E.assets||[]).forEach(a=>{if(a.kind!=="audio"){const id="#as_"+a.id;tl.fromTo(id,{opacity:0},{opacity:1,duration:.2,ease:"none"},a.t);tl.to(id,{opacity:0,duration:.2,ease:"none"},Math.max(a.t,a.t+a.d-.2))}});
  (E.shapes||[]).forEach(a=>{const id="#shp_"+a.id;tl.fromTo(id,{opacity:0},{opacity:1,duration:.2,ease:"none"},a.t);tl.to(id,{opacity:0,duration:.2,ease:"none"},Math.max(a.t,a.t+a.d-.2))});
  (E.ntexts||[]).forEach(n=>pop("#nt_"+n.id,n.t));
  const FXC=["#ff3b30","#ff9500","#ffe600","#34c759","#00c7ff","#5e5ce6","#ff2d95"];
  Object.keys(E.fx||{}).forEach(id=>{const f=E.fx[id],el=document.getElementById(id);if(!el)return;const us=[...el.querySelectorAll(".fxu")];if(!us.length)return;
    const n=us.length,T=+el.dataset.start+(f.off||0),D=Math.max(.3,f.d||1.2),rnd=i=>{const x=Math.sin((i+1)*12.9898)*43758.5453;return x-Math.floor(x)};
    const step=Math.max(.03,Math.min(.2,(D-.5)/Math.max(1,n-1)));
    us.forEach((u,i)=>{
      if(f.type==="alpha"){const r=T+rnd(i)*Math.max(.1,D-.3);tl.fromTo(u,{opacity:0},{opacity:1,duration:.05,ease:"none"},r);tl.to(u,{opacity:.15,duration:.05,ease:"none"},r+.09);tl.to(u,{opacity:1,duration:.05,ease:"none"},r+.17)}
      else if(f.type==="flicker"){const r=T+rnd(i)*Math.max(.1,D-.4);[[0,0],[.06,1],[.12,.1],[.2,1],[.26,.4],[.33,1]].forEach(a=>tl.to(u,{opacity:a[1],duration:.04,ease:"none"},r+a[0]))}
      else if(f.type==="wordblink"){const b=T+i*Math.max(.05,Math.min(.5,(D-.4)/Math.max(1,n-1)));[[0,0],[.1,1],[.2,0],[.3,1]].forEach(a=>tl.to(u,{opacity:a[1],duration:.04,ease:"none"},b+a[0]))}
      else if(f.type==="bottomup")tl.fromTo(u,{y:70,opacity:0,filter:"blur(16px)"},{y:0,opacity:1,filter:"blur(0px)",duration:.55,ease:"power3.out"},T+i*step);
      else if(f.type==="fadeupout"){tl.fromTo(u,{y:40,opacity:0},{y:0,opacity:1,duration:.5,ease:"power2.out"},T+i*step*.6);tl.to(u,{y:-40,opacity:0,duration:.5,ease:"power2.in"},T+Math.max(.5,D-.5)+i*step*.3)}
      else if(f.type==="opacity")tl.fromTo(u,{opacity:0},{opacity:1,duration:Math.min(D,.8),ease:"none"},T);
      else if(f.type==="smooth"){const q=Math.min(D/2,.9);tl.fromTo(u,{opacity:0,scale:.94},{opacity:1,scale:1,duration:q,ease:"power2.inOut"},T);tl.to(u,{opacity:0,scale:1.04,duration:q,ease:"power2.inOut"},T+D-q)}
      else if(f.type==="lift")tl.fromTo(u,{y:90,opacity:0,scale:.85},{y:0,opacity:1,scale:1,duration:.6,ease:"back.out(1.7)"},T+i*.07);
      else if(f.type==="rainbow"){for(let j=0;j<6;j++)tl.fromTo(u,{color:FXC[(i+j)%7]},{color:FXC[(i+j+1)%7],duration:D/6,ease:"none",immediateRender:j===0},T+j*D/6)}
      else if(f.type==="sweep"){const cy=1,per=D;for(let c=0;c<cy;c++){const t0=T+c*per+i*(per*.55/n);tl.fromTo(u,{filter:"brightness(1)",scale:1},{filter:"brightness(2.6)",scale:1.14,duration:per*.12,ease:"power1.out",immediateRender:false},t0);tl.to(u,{filter:"brightness(1)",scale:1,duration:per*.2,ease:"power1.in"},t0+per*.12)}}
    })});
  Object.keys(E.kf||{}).forEach(id=>{const k=(E.kf[id]||[]).slice().sort((a,b)=>a.t-b.t);if(!k.length||!document.getElementById(id))return;const sel="#"+id,f=k[0];if(document.getElementById(id).dataset.ed==="text")tl.getTweensOf(sel).forEach(x=>x.kill());   // keyframes: x/y px, scaleX/scaleY, opacity; held before the first and after the last
    tl.set(sel,{x:f.x,y:f.y,scaleX:f.sx,scaleY:f.sy,opacity:f.o},0);
    for(let i=1;i<k.length;i++){const a=k[i-1],b=k[i];tl.to(sel,{x:b.x,y:b.y,scaleX:b.sx,scaleY:b.sy,opacity:b.o,duration:Math.max(.01,b.t-a.t),ease:a.e==="linear"?"none":"power2.inOut"},a.t)}});
  (E.zooms||[]).forEach(z=>{const up=1+(z.amt||.12),t=z.t,d=Math.max(.3,z.d);
    const zi=z.ease==="linear"?"none":z.ease==="snap"?"expo.out":"power3.out",zo=z.ease==="linear"?"none":z.ease==="snap"?"expo.inOut":"power2.inOut";
    if(z.type==="out")tl.fromTo(ZT,{scale:up},{scale:1,duration:d,ease:z.ease?zi:"power2.out"},t);
    else{const a=z.type==="pulse"?.25:.3;tl.fromTo(ZT,{scale:1},{scale:up,duration:a,ease:zi},t);tl.to(ZT,{scale:1,duration:Math.max(.1,d-a),ease:zo},t+a);}});
  window.__timelines=window.__timelines||{};window.__timelines["main"]=tl;tl.seek(0);
  applyGrade(E);
}
buildTL(E0);
/* hooks used only by the Edit tab */
window.__rrE=()=>CUR;window.__rrDur=@DUR@;
window.__rrApply=buildTL;
window.__rrStyles=E=>{CUR=E;FXDIRTY=false;applyStyles(E);if(FXDIRTY){const t=LASTT;buildTL(E);window.__rrSeek(t,false)}};
try{document.fonts.ready.then(()=>{if(CUR)window.__rrStyles(CUR)})}catch(e){}
window.__rrGrade=E=>{CUR=E;applyGrade(E)};
window.__rrSeek=(t,playing)=>{
  LASTT=t;tl.seek(t,false);
  document.querySelectorAll(".clip").forEach(el=>{
    const s=+el.dataset.start,d=+el.dataset.duration,on=t>=s-.001&&t<s+d;
    el.style.display=on?"":"none";
    if(el.tagName==="VIDEO"||el.tagName==="AUDIO"){el.muted=(el.dataset.asset&&!/editor=1/.test(location.search))?!(+el.dataset.volume>0):true;if(!el.muted)el.volume=Math.min(1,+el.dataset.volume);if(el.tagName==="AUDIO"&&/editor=1/.test(location.search)){el.pause();return}const tg=t-s+(+el.dataset.mediaStart||0);
      if(!on){if(!el.paused)el.pause();return}
      if(playing){if(el.paused)el.play().catch(()=>{});if(Math.abs(el.currentTime-tg)>.25)el.currentTime=tg}
      else{if(!el.paused)el.pause();if(Math.abs(el.currentTime-tg)>.02)el.currentTime=tg}}
  });
};
""".replace("@PG@", "true" if PG else "false").replace("@STYLEJS@", SP.JS.get(STYLE, "")).replace("@BL@", json.dumps(SP.BL[STYLE] if NEW else ([.1, .34] if NP else [.24, .6]))).replace("@SC@", "true" if SC else "false").replace("@LC@", "true" if (LC or (BP and SP.BP_CASE[STYLE] == "lower")) else "false").replace("@NP@", "true" if NP else "false").replace("@STY@", json.dumps(STYLE or "zoomwave")).replace("@BLOOM@", "true" if (SC or NP or NEW) else "false").replace("@E@", json.dumps({"el": ED.get("el") or {}, "zooms": ZOOMS, "grade": GR, "previewGrade": bool(a.draft), "txt": ED.get("txt") or {}, "tstyle": ED.get("tstyle") or {}, "fx": ED.get("fx") or {}, "ntexts": NTEXTS, "timing": ED.get("timing") or {}, "hidden": ED.get("hidden") or {}, "assets": ASSETS, "shapes": SHAPES, "kf": ED.get("kf") or {}, "captions": ED.get("captions") or {"on": False, "pos": "bottom", "color": "white", "size": 64}})).replace("@DUR@", str(DUR)).replace("@FLASH@", json.dumps(FLASH)).replace("@JS@", "\n".join(js))
BED = f'<audio id="bed" src="assets/bed.wav" data-start="0" data-duration="{DUR}" data-track-index="120" data-volume="1"></audio>' if (OUT / "assets/bed.wav").exists() else ""
CUTV = f'<video id="cut" class="clip" src="{CUT_SRC}" muted playsinline data-start="0" data-duration="{round(CUT_LEN, 2)}" data-track-index="1"></video>' if HAS_CUT else ""
NPHTML = ""
if NP:
    NPHTML = ('<svg id="swoosh" class="clip" data-start="0" data-duration="%s" data-track-index="96" viewBox="0 0 1080 300"><path d="M -60 250 C 260 120, 640 330, 1140 150" stroke-dasharray="1700" stroke-dashoffset="1700"/></svg>' % DUR
              + '<div id="chap" class="clip" data-start="0" data-duration="%s" data-track-index="95"><i></i>' % DUR + "".join('<span class="cn">%02d</span>' % (k_ + 1) for k_ in range(len(FLASH) + 1)) + '<b>00</b></div>')
if NP:      # Neon Pulse: a stack of glass tiles pops in beside the speaker at every second chapter change, on the emptier side; each icon matches what is being said at that moment
    _fc = [f["box"][0] + f["box"][2] / 2 for f in FACES]; _side = "right" if _fc and sorted(_fc)[len(_fc) // 2] < 540 else "left"
    _ar = [x for x in SCENES if x.get("kind") == "aroll" and x["end"] - x["start"] >= 2.6]
    for e_, x_ in enumerate(_ar[1::2]):      # every second speaker scene (never over a card or B-roll)
        t_ = round(x_["start"] + .35, 2)
        NPHTML += "".join('<div id="npt%d_%d" class="nptile clip" data-t0="%s" data-j="%d" data-start="0" data-duration="%s" data-track-index="%d" style="%s:44px;top:%dpx">%s</div>' % (e_, k_, t_, k_, DUR, 90 - k_, _side, 330 + 148 * k_, IC.svg(g_, 70)) for k_, g_ in enumerate(ctx_icons(x_["start"], 4)))
SP.SCENERY = IC.scenery(((BR or {}).get("world") or {}).get("scenery", ""))   # backdrop Claude drew for this video's topic
if NEW: NPHTML += SP.html(STYLE, DUR, BRAND, CHEST_BOTTOM)
import style_art as SA
NPHTML += SA.html(STYLE or "zoomwave", DUR)
H = f"""<!doctype html><html lang="en"><head><meta charset="UTF-8"/><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
<video id="aroll" class="clip" data-ed="roll" data-label="You (camera)" src="{AROLL_SRC}" playsinline data-has-audio="true" data-start="0" data-duration="{DUR}" data-track-index="0"></video>
{CUTV}
{chr(10).join(layers)}
{chr(10).join(els)}
{chr(10).join(caps)}
{BED}
<div id="flash" class="clip" data-start="0" data-duration="{DUR}" data-track-index="99"></div>
{NPHTML}<div id="bloom" class="clip" data-start="0" data-duration="{DUR}" data-track-index="98"></div><div id="leak" class="clip" data-start="0" data-duration="{DUR}" data-track-index="97"></div>
</div>
<script>{JS}</script></body></html>"""
(OUT / "sfx_events.json").write_text(json.dumps(sorted(EV, key=lambda e: e["t"]), indent=1)); H = H.replace("@AROLL@", AROLL_FULL).replace("@BPDY@", str(BP_DY))
for _id, _o in (ED.get("timing") or {}).items():       # the render reads the attributes, so bake the realtor's new timing into them
    H = re.sub(r'(<[a-z]+ id="%s"[^>]*?)data-start="[^"]*" data-duration="[^"]*"' % re.escape(_id), lambda m: f'{m[1]}data-start="{_o["t"]}" data-duration="{_o["d"]}"', H)
if not a.draft and ED.get("hidden"): H = H.replace("</style>", "".join("#%s," % i for i in ED["hidden"]).rstrip(",") + "{opacity:0!important}</style>", 1)
(OUT / "index.html").write_text(H, encoding="utf-8")
(OUT / "build_report.json").write_text(json.dumps({"duration": DUR, "scenes": len(SCENES), "words": [{"text": r[0], "mode": r[1], "font_px": r[2], "t": r[3]} for r in REPORT], "warnings": WARN, "src_dur": round(SRC_DUR, 2), "scenes_info": [{"id": x.get("id", ""), "start": x["start"], "end": x["end"], "ss": x.get("_ss", x["start"]), "se": x.get("_se", x["end"]), "label": x.get("label", ""), "kind": x.get("kind", "aroll")} for x in SCENES], "captions": len(CAPL), "mode": "draft" if a.draft else "final", "graded": BAKE, "zooms": len(ZOOMS)}, indent=1))
for r in REPORT: print(r)
print("wrote", OUT / "index.html", "|", len(SCENES), "scenes |", DUR, "s |", len(WARN), "warnings"); activity.log(P, f"Built {len(SCENES)} scenes, {DUR:.0f} seconds" + (f" ({len(WARN)} heads-up)" if WARN else ""), "building")
