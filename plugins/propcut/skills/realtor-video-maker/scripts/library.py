#!/usr/bin/env python3
"""The realtor's own library of reference links and styles. It lives in their home folder (~/.propcut/library.json),
never inside a project and never in the plugin, so it follows them across projects and is not part of the shipped package.

Every reference link the realtor attaches is saved here automatically (intake server), and `reference_status.py` fills in
what Claude learned (closest style, accent colour, what could not be copied). A saved entry is reused, not re-studied.
Styles save themselves too, with no button: the look made from each reference when a film is delivered (`record_film`, called by
`post_result.py ready`), and every style the realtor made with the style engine in ~/lemo-my-styles (`sync_my_styles`).

Usage:
  library.py list
  library.py add <url> [--title T] [--style lemo:dark-keynote] [--accent #FF7A1A] [--note "..."] [--status cloned|partial|saved] [--kind reference|style]
  library.py add --kind style --title "My look" --style lemo:dark-keynote --accent #FF7A1A --note "..."
  library.py remove <id>
"""
import argparse, hashlib, json, os, pathlib, re, sys, time, urllib.parse

HOME = pathlib.Path(os.environ.get("PROPCUT_HOME") or pathlib.Path.home() / ".propcut")
FILE = HOME / "library.json"
MAX = 500


def _load():
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and isinstance(d.get("items"), list) else {"items": []}
    except Exception:
        return {"items": []}


def _save(d):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = FILE.with_suffix(".tmp"); tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8"); tmp.replace(FILE)


def norm_url(u):
    """same video, same entry: lower-case host, no fragment, no tracking parameters, no trailing slash"""
    p = urllib.parse.urlsplit(str(u).strip())
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.lower().startswith(("utm_", "si", "igsh", "fbclid", "invite_code", "sender", "sfo"))]
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), urllib.parse.urlencode(q), ""))


def _id(kind, key):
    return kind[:3] + "_" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]


def sync_my_styles():
    """styles the realtor made with the style engine live in ~/lemo-my-styles/<slug>/style.json: every one is added here by itself"""
    root = pathlib.Path(os.environ.get("LEMO_MY_STYLES") or pathlib.Path.home() / "lemo-my-styles")
    try: folders = [d for d in root.iterdir() if (d / "style.json").is_file()]
    except OSError: return
    known = {x.get("slug") for x in _load()["items"] if x.get("kind") == "style"}
    for d in folders:
        if d.name in known: continue
        try: j = json.loads((d / "style.json").read_text(encoding="utf-8-sig"))
        except Exception: continue
        e = upsert("style", title=str(j.get("en") or j.get("slug") or d.name), style="lemo:" + str(j.get("based_on") or ""), note="Your own style" + (f", based on {j['based_on']}" if j.get("based_on") else ""), status="cloned")
        dd = _load()
        for x in dd["items"]:
            if x["id"] == e["id"]: x["slug"] = d.name
        _save(dd)


def record_film(project):
    """called when a film is delivered: the look that was made from each reference link becomes a style in the library, with no button to press"""
    try: refs = json.loads((pathlib.Path(project) / "references.json").read_text(encoding="utf-8")).get("links", [])
    except Exception: return 0
    try: brief = json.loads((pathlib.Path(project) / "brief.json").read_text(encoding="utf-8-sig"))
    except Exception: brief = {}
    prompt = str(brief.get("prompt") or "").strip()
    n = 0
    for r in refs:      # every link that went into a delivered video is kept, with the prompt that was used, so the next video is one click
        try: upsert("reference", r.get("url", ""), title=str(r.get("title") or ""), style=str(r.get("style") or ""), accent=str(r.get("accent") or ""), note=str(r.get("note") or ""), status=r.get("status") if r.get("status") in ("cloned", "partial") else "saved", used=True, prompt=prompt)
        except ValueError: continue
        n += 1
        if r.get("status") not in ("cloned", "partial") or not r.get("style"): continue
        ref = find(r.get("url", "")) or {}
        host = urllib.parse.urlsplit(r["url"]).netloc.replace("www.", "")
        upsert("style", title="Look of " + (ref.get("title") or host), style=r["style"], accent=ref.get("accent", ""), note=r.get("note") or ref.get("note", ""), status="cloned", used=True)
    return n


def items():
    sync_my_styles()
    return sorted(_load()["items"], key=lambda x: x.get("updated", 0), reverse=True)


def upsert(kind="reference", url="", title="", style="", accent="", note="", status="saved", used=False, prompt=""):
    """add a new entry, or update the one with the same link (or the same style name). Empty fields never erase what is saved."""
    kind = "style" if kind == "style" else "reference"
    key = norm_url(url) if kind == "reference" else re.sub(r"\s+", " ", title.strip().lower())
    if not key: raise ValueError("a reference needs a link, a style needs a name")
    if kind == "reference" and not re.match(r"https?://\S+$", url.strip()): raise ValueError("not a web link")
    d = _load(); iid = _id(kind, key); now = time.time()
    e = next((x for x in d["items"] if x.get("id") == iid), None)
    if e is None:
        e = {"id": iid, "kind": kind, "created": now, "uses": 0, "status": "saved"}; d["items"].append(e)
    if kind == "reference": e["url"] = url.strip()[:500]
    for k, v in (("title", title), ("style", style), ("accent", accent), ("note", note)):
        if v: e[k] = str(v).strip()[:400]
    if prompt: e["prompt"] = str(prompt).strip()[:2000]      # the prompt that made a finished video with this link, so it can be used again with one click
    if status and (status != "saved" or e.get("status") in (None, "saved")): e["status"] = status
    if used: e["uses"] = e.get("uses", 0) + 1
    e["updated"] = now
    d["items"] = sorted(d["items"], key=lambda x: x.get("updated", 0), reverse=True)[:MAX]
    _save(d); return e


def remove(iid):
    d = _load(); n = len(d["items"]); d["items"] = [x for x in d["items"] if x.get("id") != iid]
    _save(d); return n - len(d["items"])


def find(url):
    k = norm_url(url); return next((x for x in _load()["items"] if x.get("kind") == "reference" and norm_url(x.get("url", "")) == k), None)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("list")
    a_ = sp.add_parser("add"); a_.add_argument("url", nargs="?", default="")
    for f in ("title", "style", "accent", "note"): a_.add_argument("--" + f, default="")
    a_.add_argument("--status", default="saved", choices=["saved", "cloned", "partial", "failed"]); a_.add_argument("--kind", default="reference", choices=["reference", "style"])
    r_ = sp.add_parser("remove"); r_.add_argument("id")
    a = ap.parse_args()
    if a.cmd == "list":
        for x in items(): print(x["id"], x.get("kind"), x.get("status"), x.get("style", ""), x.get("url") or x.get("title", ""), "-", x.get("note", ""))
    elif a.cmd == "add":
        try: e = upsert(a.kind, a.url, a.title, a.style, a.accent, a.note, a.status); print("library:", e["id"], e.get("status"))
        except ValueError as ex: sys.exit(str(ex))
    else: print("removed", remove(a.id))
