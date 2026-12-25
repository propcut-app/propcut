#!/usr/bin/env python3
"""Quick read of an uploaded video for the Brief tab's phone preview.

Usage: preview_summary.py <project_folder>
Takes the newest file in <project>/uploads/video, transcribes its first 60 s with faster-whisper (the same small.en model transcribe.py uses),
picks a hook, a key figure, a short lead-in line and a label from what is actually said, and writes <project>/preview.json:
  {"hook": "REFUND TAX CANADA", "small": "only on your first", "front": "$2,000", "cap": "REFUNDS", "source": "quick", "words": 143}
This is a fast keyword read, not a summary by Claude; once Claude plans the scenes the interface uses the plan's own hook text instead.
The interface shows <project>/preview.pending while this runs. Nothing leaves the computer."""
import collections, json, pathlib, re, subprocess, sys, time

STOP = set("""a about above after again all also am an and any are aren't as at be because been before being below between both but by can can't cannot could couldn't did didn't do does doesn't doing don't down during each few for from further get got had hadn't has hasn't have haven't having he he'd he'll he's her here here's hers herself him himself his how how's i i'd i'll i'm i've if in into is isn't it it's its itself just let's like me more most mustn't my myself no nor not now of off on once only or other ought our ours ourselves out over own really same shan't she she'd she'll she's should shouldn't so some such than that that's the their theirs them themselves then there there's these they they'd they'll they're they've this those through to too under until up us very was wasn't we we'd we'll we're we've were weren't what what's when when's where where's which while who who's whom why why's will with won't would wouldn't you you'd you'll you're you've your yours yourself yourselves yeah okay ok um uh gonna wanna kind sort thing things way lot actually basically going know think want need make made right well see say said one two three first second get gets""".split())


def main():
    P = pathlib.Path(sys.argv[1]); vids = sorted((P / "uploads" / "video").glob("*.*"), key=lambda f: f.stat().st_mtime, reverse=True)
    pend = P / "preview.pending"; out = P / "preview.json"
    if not vids: sys.exit("no uploaded video")
    pend.write_text(str(time.time()))
    try:
        import numpy as np
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-t", "60", "-i", str(vids[0]), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True, timeout=120).stdout
        audio = np.frombuffer(pcm, dtype=np.float32)
        from faster_whisper import WhisperModel
        segs, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(audio, language="en", vad_filter=True)
        text = " ".join(s.text.strip() for s in segs).strip()
    except Exception as e:
        pend.unlink(missing_ok=True); sys.exit(f"could not read the speech: {e}")
    if len(text.split()) < 6:
        pend.unlink(missing_ok=True); sys.exit("not enough speech to summarise")
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    toks = lambda s: [w for w in re.findall(r"[A-Za-z][A-Za-z'\-]*", s)]
    kw = lambda s: [w for w in toks(s) if w.lower() not in STOP and len(w) > 2]
    freq = collections.Counter(w.lower() for w in kw(text))
    # key figure: money first, then percentages, then other numbers (most repeated, else first)
    nums = re.findall(r"\$\s?\d[\d,]*(?:\.\d+)?\s?[kKmM]?|\d[\d,]*(?:\.\d+)?\s?%|\b\d[\d,]{2,}\b", text)
    nums = [re.sub(r"\s+", "", n) for n in nums]
    nums = [n for n in nums if not re.fullmatch(r"(19|20)\d\d", n)]   # a year is not the figure the video is about
    pri = lambda n: 0 if n.startswith("$") else 1 if n.endswith("%") else 2
    front = ""
    if nums:
        cnt = collections.Counter(nums); front = sorted(cnt, key=lambda n: (pri(n), -cnt[n], nums.index(n)))[0]
    top = [w for w, _ in freq.most_common(8)]
    if not front: front = " ".join(w.title() for w in top[:2]) or "Just listed"
    # lead-in line: the few words spoken just before the figure, else the first words of the sentence that has it
    small = ""
    if nums and front[0] in "$0123456789":
        m = re.search(re.escape(front.replace("$", "")).replace(",", ",?"), text.replace("$ ", "$"))
        if m:
            before = toks(text[:m.start()])[-4:]
            small = " ".join(before).lower()
    if not small and len(sents) > 1: small = " ".join(toks(sents[1])[:4]).lower()
    ws_ = small.split()
    while ws_ and (ws_[-1].lower() in STOP or len(ws_[-1]) < 3): ws_.pop()
    small = " ".join(ws_)[:28].strip()
    # hook: the strongest words of the opening line (question or statement), at most 3
    first = kw(sents[0]) if sents else []
    seen = []; [seen.append(w) for w in first if w.lower() not in [s.lower() for s in seen]]
    hook = " ".join(seen[:3]).upper() or " ".join(top[:2]).upper() or "WATCH THIS"
    cap = (top[0] if top else "key point").upper()
    if cap in hook.split(): cap = (top[1] if len(top) > 1 else "key point").upper()
    res = {"hook": hook[:28], "small": small, "front": front[:14], "cap": cap[:20], "source": "quick", "words": len(text.split()), "at": time.time()}
    tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8"); tmp.replace(out)
    pend.unlink(missing_ok=True); print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
