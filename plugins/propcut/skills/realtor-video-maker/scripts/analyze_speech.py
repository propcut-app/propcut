#!/usr/bin/env python3
"""Speech analysis + smart cut engine (Phase 2 and 3 of references/pro-editor-spec.md).

Usage: analyze_speech.py <project> [--source FILE] [--start S] [--max SECONDS] [--silence 0.4]
                         [--no-fillers] [--no-retakes] [--keep-pauses] [--review | --apply] [--model small.en] [--language en]

  (default)  analyze the RAW upload, write the decision list, then apply it
  --review   analyze only: writes work/edl.json + work/transcript_edit.txt and stops, so the user can switch cuts on/off
  --apply    skip analysis, read work/edl.json (cuts with "enabled": false are kept) and render work/aroll_full.mp4

The raw upload is never touched. Writes in <project>/work/:
  raw_transcript.json   word timestamps of the raw footage (absolute seconds in the source)
  edl.json              the edit decision list: settings, audio quality, every cut with kind, reason, removed text, enabled flag
  transcript_edit.txt   the transcript with every proposed cut marked inline (human readable)
  aroll_full.mp4        1080x1920 30 fps, cuts applied, 20 ms audio fades at every join (previous one kept as aroll_full.prev.mp4)
  transcript.json       word timestamps re-timed to aroll_full.mp4 (what the builders read)
  deadair.json          kept ranges of the source (older scripts read this)
  faces.json            face boxes re-measured on the new video

Cut kinds
  silence   pause between words. Sentence-final pauses keep 0.35 s, mid-sentence pauses keep 0.14 s; pauses shorter than --silence are left alone
  filler    um / uh / er / ah / hmm
  retake    a phrase said again right after: the EARLIER take goes, the last take stays (enabled when 4+ words repeat)
  repeat    short stutter ("the the", "I'm a I'm a"); single-word repeats are only suggested (enabled false)
  restart   spoken restarts ("sorry", "let me start again", "take two"): suggested (enabled false)
Cuts always sit in the gap between two words, never inside a word."""
import argparse, json, pathlib, re, shutil, subprocess, sys, time
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--source"); ap.add_argument("--start", type=float, default=0)
ap.add_argument("--max", type=float, default=90.0, help="longest finished video in seconds")
ap.add_argument("--scan", type=float, default=240.0, help="longest stretch of raw footage analyzed")
ap.add_argument("--silence", type=float, default=0.4, help="pauses at least this long are shortened (seconds); larger = fewer cuts")
ap.add_argument("--no-fillers", action="store_true"); ap.add_argument("--no-retakes", action="store_true"); ap.add_argument("--keep-pauses", action="store_true")
ap.add_argument("--review", action="store_true"); ap.add_argument("--apply", action="store_true")
ap.add_argument("--model", default="small.en"); ap.add_argument("--language"); a = ap.parse_args(); import activity; activity.log(a.project, "Finding the pauses and mistakes to cut", "reading")
P = pathlib.Path(a.project); W = P / "work"; W.mkdir(exist_ok=True)
try:      # the interface's "Editing controls" (brief.editing) are the defaults; flags typed here still win
    _ed = json.loads((P / "brief.json").read_text(encoding="utf-8-sig")).get("editing") or {}
    if _ed.get("fillers") is False: a.no_fillers = True
    if _ed.get("retakes") is False: a.no_retakes = True
    if _ed.get("silence") == "off": a.keep_pauses = True
    elif _ed.get("silence") and a.silence == 0.4: a.silence = float(_ed["silence"])
except Exception: pass
VF = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30"
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-g", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
FADE = 0.02
FILLERS = {"um", "umm", "uh", "uhh", "er", "erm", "ah", "ahh", "hmm", "hm", "mm", "mmm", "eh"}
RESTART = [r"\bsorry\b", r"\blet me (start|say that|do that|try that) (over|again)\b", r"\bone more time\b", r"\btake (two|2|three|3)\b", r"\bstart (over|again)\b"]
tok = lambda s: re.sub(r"[^a-z0-9']", "", s.lower())
def rd(p): return json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig"))

def source():
    if a.source: return pathlib.Path(a.source)
    v = sorted((P / "uploads" / "video").glob("*")) if (P / "uploads/video").exists() else []
    if not v: sys.exit("no video in uploads/video (or pass --source)")
    return v[-1]

# ---------------------------------------------------------------- analysis
def transcribe(src):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.start), "-t", str(a.scan), "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    from faster_whisper import WhisperModel
    m = WhisperModel(a.model, device="cpu", compute_type="int8")
    # the prompt nudges Whisper to keep disfluencies instead of cleaning them up
    segs, info = m.transcribe(audio, word_timestamps=True, language=a.language or ("en" if a.model.endswith(".en") else None), vad_filter=False,
                              initial_prompt="Umm, so, uh, I'm going to, um, you know, I'm going to say this. Uh, yes.", condition_on_previous_text=False)
    words = [{"text": w.word.strip(), "start": round(a.start + w.start, 3), "end": round(a.start + w.end, 3)} for s in segs for w in (s.words or []) if w.word.strip()]
    return words, audio, info.language

def quality(audio):
    """loudness and noise floor of the voice: simple numbers the editor can act on"""
    n = 16000 // 20; k = len(audio) // n
    if k < 20: return {}
    rms = np.sqrt((audio[:k * n].reshape(k, n) ** 2).mean(axis=1) + 1e-12); db = 20 * np.log10(rms)
    floor, speech = float(np.percentile(db, 10)), float(np.percentile(db, 90))
    snr = speech - floor; peak = float(20 * np.log10(np.abs(audio).max() + 1e-9))
    note = "clean" if snr >= 30 else "some background noise: apply light noise reduction" if snr >= 20 else "noisy: noise reduction recommended"
    return {"speech_level_db": round(speech, 1), "noise_floor_db": round(floor, 1), "snr_db": round(snr, 1), "peak_db": round(peak, 1), "verdict": note,
            "needs_normalisation": speech < -26 or speech > -12}

def find_cuts(words):
    cuts = []; N = len(words)
    def gap_bounds(i):   # free time between word i and word i+1
        return words[i]["end"], words[i + 1]["start"]
    # silences (kept short, natural pauses preserved)
    if not a.keep_pauses:
        for i in range(N - 1):
            e, s = gap_bounds(i); g = s - e
            if g < a.silence: continue
            final = words[i]["text"].rstrip('"\'”’)').endswith((".", "?", "!"))
            keep = 0.35 if final else 0.14
            if g - keep < 0.12: continue
            cuts.append({"start": round(e + keep / 2, 3), "end": round(s - keep / 2, 3), "kind": "silence", "enabled": True,
                         "reason": f"{g:.2f} s pause {'after a sentence (0.35 s kept)' if final else 'inside a sentence (0.14 s kept)'}", "removed": "", "confidence": 0.9})
    # fillers
    if not a.no_fillers:
        for i, w in enumerate(words):
            if tok(w["text"]) in FILLERS:
                s0 = words[i - 1]["end"] if i else w["start"] - .1; s1 = words[i + 1]["start"] if i + 1 < N else w["end"] + .1
                cuts.append({"start": round(min(w["start"] - .02, w["start"]), 3) if s0 > w["start"] - .02 else round(max(s0 + .02, w["start"] - .04), 3),
                             "end": round(min(s1 - .02, w["end"] + .06), 3) if s1 - .02 > w["end"] else round(w["end"], 3), "kind": "filler", "enabled": True,
                             "reason": f"filler word '{w['text']}'", "removed": w["text"], "confidence": 0.85})
    # false starts: a word cut off mid-way ("Wish a-")
    for i, w in enumerate(words):
        if re.search(r"[-\u2013\u2014]$", w["text"]) and len(tok(w["text"])) <= 8:
            lone = not tok(w["text"]) and i > 0      # a bare dash: the word before it was cut off too ("Wish a -")
            s0 = (words[i - 2]["end"] if i > 1 else words[i - 1]["start"] - .1) if lone else (words[i - 1]["end"] if i else w["start"] - .1)
            s1 = words[i + 1]["start"] if i + 1 < N else w["end"] + .1
            st = (words[i - 1]["start"] - .03) if lone else w["start"] - .05
            if lone and i > 1 and words[i - 2]["end"] - words[i - 2]["start"] < .05: st = words[i - 2]["start"] - .03; s0 = words[i - 3]["end"] if i > 2 else s0      # a zero-length word before it belongs to the same false start
            cuts.append({"start": round(max(s0 + .02, st), 3), "end": round(min(s1 - .02, w["end"] + .08), 3), "kind": "filler", "enabled": True,
                         "reason": f"false start '{w['text']}' (word cut off)", "removed": w["text"], "confidence": 0.7})
    # retakes and repeats: keep the LAST take
    if not a.no_retakes:
        T = [tok(w["text"]) for w in words]; i = 0
        while i < N - 1:
            best = None
            for n in range(min(14, (N - i) // 1), 0, -1):
                ph = T[i:i + n]
                if len(ph) < n or not all(ph): continue
                for j in range(i + n, min(N - n + 1, i + n + 40)):     # later occurrence within about 40 words
                    if T[j:j + n] == ph:
                        adj = (j == i + n)
                        if n >= 4 or (n == 3 and j - (i + n) <= 8) or (adj and n >= 2) or (adj and n == 1):
                            best = (n, j, adj); break
                if best: break
            if best:
                n, j, adj = best
                s_ = words[i]["start"] - .03; e_ = words[j]["start"] - .03
                if i and s_ < words[i - 1]["end"]: s_ = (words[i - 1]["end"] + words[i]["start"]) / 2
                if e_ < words[j - 1]["end"]: e_ = (words[j - 1]["end"] + words[j]["start"]) / 2
                kind = "retake" if n >= 3 else "repeat"
                gap = j - i - n      # words between the two takes: a long gap with a short repeat is a list pattern ('... million. The fifth ...'), not a retake, so it is only suggested
                en = (adj and n >= 2) or (n >= 4 and gap <= max(2 * n, n + 6))
                cuts.append({"start": round(s_, 3), "end": round(e_, 3), "kind": kind, "enabled": en,
                             "reason": f"'{' '.join(w['text'] for w in words[i:i + n])}' is said again {words[j]['start'] - words[i]['start']:.1f} s later; the last take is kept" + ("" if en else " (suggestion: check it)"),
                             "removed": " ".join(w["text"] for w in words[i:j]), "confidence": 0.9 if n >= 4 else 0.6})
                i = j; continue
            i += 1
        # spoken restarts: only suggested
        text = " ".join(T)
        for i in range(N):
            seg = " ".join(T[i:i + 4])
            if any(re.search(p, seg) for p in RESTART) and re.search(RESTART[0], T[i]) or any(re.match(p, seg) for p in RESTART[1:]):
                k = i
                while k > 0 and not words[k - 1]["text"].rstrip('"\'”’)').endswith((".", "?", "!")): k -= 1
                cuts.append({"start": round(words[k]["start"] - .03, 3), "end": round(words[min(i + 3, N - 1)]["end"] + .03, 3), "kind": "restart", "enabled": False,
                             "reason": "spoken restart phrase (suggestion: check it)", "removed": " ".join(w["text"] for w in words[k:i + 4]), "confidence": 0.4})
    return sorted(cuts, key=lambda c: c["start"])

def merged(cuts, lo, hi):
    on = sorted([(max(c["start"], lo), min(c["end"], hi)) for c in cuts if c.get("enabled", True) and c["end"] > c["start"]])
    out = []
    for s, e in on:
        if out and s <= out[-1][1] + 1e-3: out[-1] = (out[-1][0], max(out[-1][1], e))
        else: out.append((s, e))
    return out

def keeps_from(cuts, lo, hi):
    ks, pos = [], lo
    for s, e in merged(cuts, lo, hi):
        if s - pos > 0.05: ks.append((round(pos, 3), round(s, 3)))
        pos = e
    if hi - pos > 0.05: ks.append((round(pos, 3), round(hi, 3)))
    return ks

def edit_text(words, cuts):
    """the transcript with each proposed cut marked inline"""
    marks = sorted(cuts, key=lambda c: c["start"]); out = []; m = 0
    for w in words:
        while m < len(marks) and marks[m]["start"] <= w["start"]:
            c = marks[m]; out.append(f"[{'CUT' if c['enabled'] else 'SUGGESTED CUT'} {c['kind']} {c['end'] - c['start']:.2f}s{': ' + c['removed'] if c['removed'] else ''}]"); m += 1
        inside = any(c["enabled"] and c["start"] <= w["start"] and w["end"] <= c["end"] + .02 and c["kind"] != "silence" for c in cuts)
        out.append(f"~~{w['text']}~~" if inside else w["text"])
    return " ".join(out)

# ---------------------------------------------------------------- apply
def apply(src, edl, words):
    lo, hi = edl["range"]; ks = keeps_from(edl["cuts"], lo, hi)
    total = 0; capped = []
    for s, e in ks:               # cap the finished length at a sentence end
        if total + (e - s) > a.max:
            cand = [w for w in words if s < w["end"] <= s + (a.max - total) and w["text"].rstrip('"\'”’)').endswith((".", "?", "!"))]
            e2 = (cand[-1]["end"] + .35) if cand else s + (a.max - total)
            if e2 - s > .3: capped.append((s, round(min(e2, e), 3)))
            break
        capped.append((s, e)); total += e - s
    ks = capped
    if not ks: sys.exit("nothing left after the cuts")
    fc = []
    for i, (s, e) in enumerate(ks):
        d = e - s
        fc.append(f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,{VF}[v{i}]")
        fc.append(f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,afade=t=in:d={FADE},afade=t=out:st={max(d - FADE, 0):.3f}:d={FADE}[a{i}]")
    fc.append("".join(f"[v{i}][a{i}]" for i in range(len(ks))) + f"concat=n={len(ks)}:v=1:a=1[v][a]")
    out = W / "aroll_full.mp4"
    if out.exists(): shutil.copy(out, W / "aroll_full.prev.mp4")
    tmp = W / "aroll_full.new.mp4"
    script = W / "edl.filter.txt"; script.write_text(";\n".join(fc), encoding="utf-8")
    for opt in ("-/filter_complex", "-filter_complex_script"):      # ffmpeg 7 renamed the script option
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), opt, str(script), "-map", "[v]", "-map", "[a]"] + ENC + [str(tmp)], capture_output=True, text=True)
        if r.returncode == 0 or "Unrecognized option" not in r.stderr: break
    if r.returncode: sys.exit("ffmpeg failed: " + r.stderr[-500:])
    tmp.replace(out); script.unlink()
    # re-time the transcript
    starts = []; acc = 0.0
    for s, e in ks: starts.append(acc); acc += e - s
    def remap(t):
        for (s, e), a0 in zip(ks, starts):
            if s - 1e-3 <= t <= e + 1e-3: return round(a0 + t - s, 3)
        return None
    tr = []
    for w in words:
        if w["end"] - w["start"] < .03: continue      # zero-length words are Whisper artefacts, not speech
        m = remap((w["start"] + w["end"]) / 2)
        if m is not None: tr.append({"text": w["text"], "start": max(0, round(m - (w["end"] - w["start"]) / 2, 3)), "end": round(m + (w["end"] - w["start"]) / 2, 3)})
    (W / "transcript.json").write_text(json.dumps(tr, ensure_ascii=False), encoding="utf-8")
    (W / "deadair.json").write_text(json.dumps({"kept": ks, "kept_seconds": round(acc, 1), "from": "analyze_speech.py"}))
    for f in ("faces.json",):
        if (W / f).exists(): shutil.copy(W / f, W / "faces.prev.json"); (W / f).unlink()
    fm = pathlib.Path(__file__).with_name("facemap.py")
    r = subprocess.run([sys.executable, str(fm), str(out), str(W / "faces.json")], capture_output=True, text=True)
    edl["result"] = {"seconds": round(acc, 2), "segments": len(ks), "words": len(tr), "cuts_applied": len(merged(edl["cuts"], lo, hi)), "removed_seconds": round((hi - lo) - acc, 2)}
    (W / "edl.json").write_text(json.dumps(edl, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"aroll_full.mp4: {acc:.1f} s from {hi - lo:.1f} s of footage | {len(ks)} segments | {len(tr)} words | faces: {r.stdout.strip()[:60] or r.stderr[-120:]}")

# ---------------------------------------------------------------- main
src = source(); t0 = time.time()
if a.apply and (W / "edl.json").exists() and (W / "raw_transcript.json").exists():
    edl = rd(W / "edl.json"); words = rd(W / "raw_transcript.json")
else:
    words, audio, lang = transcribe(src)
    (W / "raw_transcript.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    lo = max(a.start, words[0]["start"] - .15) if words else a.start; hi = (words[-1]["end"] + .35) if words else a.start + a.scan
    cuts = find_cuts(words)
    for n, c in enumerate(cuts, 1): c["id"] = n
    edl = {"source": str(src), "range": [round(lo, 3), round(hi, 3)], "language": lang, "audio": quality(audio),
           "settings": {"silence_min_s": a.silence, "fillers": not a.no_fillers, "retakes": not a.no_retakes, "keep_pauses": a.keep_pauses, "max_s": a.max}, "cuts": cuts}
    (W / "edl.json").write_text(json.dumps(edl, indent=1, ensure_ascii=False), encoding="utf-8")
    (W / "transcript_edit.txt").write_text(edit_text(words, cuts), encoding="utf-8")
    kinds = {}
    for c in cuts: kinds.setdefault(c["kind"], [0, 0.0])[0] += 1; kinds[c["kind"]][1] += c["end"] - c["start"]
    print(f"{len(words)} words ({lang}), audio: {edl['audio'].get('verdict', '?')} (SNR {edl['audio'].get('snr_db', '?')} dB, speech {edl['audio'].get('speech_level_db', '?')} dB)")
    print("proposed cuts: " + ", ".join(f"{k} x{n} ({sec:.1f} s)" for k, (n, sec) in kinds.items()) + f"  | {time.time() - t0:.0f} s")
    for c in cuts:
        if c["kind"] != "silence": print(f"  #{c['id']} {c['kind']:7s} {c['start']:7.2f}-{c['end']:7.2f} {'ON ' if c['enabled'] else 'off'} {c['reason'][:90]}")
if not a.review: apply(src, edl, words)
else: print("review only: edit work/edl.json (set \"enabled\": false to keep a cut), then run with --apply")
