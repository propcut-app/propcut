#!/usr/bin/env python3
"""B-roll director (Phase 6 of references/pro-editor-spec.md). Usage: suggest_broll.py <project> [--max-share 0.35]

Reads work/transcript.json (the edited timeline) and writes <project>/broll_suggestions.json, a reviewable list. Each suggestion has:
  transcript (the words it covers), start, end, duration, visual (what to show), category, search (stock search terms), source ("stock" | "user" | "card" | "ai"),
  importance ("important" | "optional"), transition, note.
Rules: the speaker stays on screen most of the time (B-roll covers at most --max-share of the video, never twice within 3.5 s, never in the first 2 s);
numbers and statistics become a CARD that needs a user-supplied figure, source and date; nothing is invented.
Claude reviews the list, drops what does not fit, then puts the chosen ones into scenes.json (media.source "stock", fetched with fetch_broll.py)."""
import argparse, json, pathlib, re, sys
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--max-share", type=float, default=0.35); a = ap.parse_args()
P = pathlib.Path(a.project); W = P / "work"
tr = json.loads((W / "transcript.json").read_text(encoding="utf-8-sig")) if (W / "transcript.json").exists() else sys.exit("no work/transcript.json")
DUR = tr[-1]["end"]
# concept -> (visual, category, stock search terms)
CONCEPTS = [
 (r"\b(kitchen|oven|cook\w*|cookies?|dinner)\b", "Kitchen, someone cooking or baking", "interior: kitchen", "kitchen cooking"),
 (r"\b(stairs?|staircase|upstairs|downstairs|laundry)\b", "A staircase or laundry room", "interior: stairs / laundry", "staircase interior"),
 (r"\b(bed ?rooms?|primary suite|suite|master)\b", "A calm bedroom", "interior: bedroom", "bedroom interior"),
 (r"\b(living room|couch|sofa|fireplace)\b", "A cosy living room", "interior: living room", "living room cozy"),
 (r"\b(yard|garden|backyard|patio|deck|lawn)\b", "A backyard or garden", "exterior: yard", "backyard garden house"),
 (r"\b(house|home|homes|listing|property|properties|neighborhood|street)\b", "A house exterior or a street of homes", "exterior: home", "house exterior"),
 (r"\b(keys?|closing|closed|sold|move-?in|moving|the move|boxes|storage|ladder)\b", "Keys, moving boxes or a closing", "lifestyle: moving", "moving boxes keys"),
 (r"\b(contract|paperwork|sign\w*|offer|inspection|appraisal|pre-?approv\w*|mortgage|loan|lender)\b", "Documents and a signing", "process: paperwork", "signing contract documents"),
 (r"\b(family|kids?|children|couple|buyers?|sellers?|crowd|guests?)\b", "A family or a couple at home", "people: family", "family home"),
 (r"\b(rain|snow|winter|december|christmas|holiday|tree|lights?)\b", "Seasonal scene: rain, snow, tree or lights", "seasonal", "christmas lights tree"),
 (r"\b(city|downtown|skyline|market|local|area)\b", "A city or neighbourhood view", "location: city", "city skyline neighborhood"),
 (r"\b(money|cash|price|prices|rates?|interest|down payment|budget|afford\w*)\b", "Cash, a calculator or a rate board", "finance", "money calculator mortgage"),
]
STAT = re.compile(r"(\$\s?\d[\d,\.]*[kmb]?|\d[\d,\.]*\s?(%|percent|million|billion|thousand|k\b)|\b\d{2,}\b)", re.I)
hits = []
text = lambda ws: " ".join(w["text"] for w in ws)
i = 0
while i < len(tr):
    w = tr[i]
    if w["start"] < 2.0: i += 1; continue
    win = tr[i:i + 8]; span = text(win)
    for pat, visual, cat, search in CONCEPTS:
        m = re.search(pat, span, re.I)
        if m and re.match(pat, tr[i]["text"].strip(".,!?").lower() + " ", re.I) or (m and tr[i]["text"].lower().strip(".,!?") in m.group(0).lower().split()):
            s0 = max(0, tr[i]["start"] - .15); d = min(3.2, max(2.0, win[-1]["end"] - s0))
            hits.append({"transcript": span, "start": round(s0, 2), "end": round(min(DUR, s0 + d), 2), "duration": round(min(DUR, s0 + d) - s0, 2), "visual": visual, "category": cat, "search": search,
                         "source": "stock", "importance": "important" if cat.startswith(("interior", "exterior", "lifestyle", "process")) else "optional", "transition": "hard cut", "note": ""})
            break
    if STAT.search(tr[i]["text"]) and not re.search(r"\b(one|two|three|four|five|first|second)\b", tr[i]["text"], re.I):
        s0 = max(0, tr[i]["start"] - .1)
        hits.append({"transcript": span, "start": round(s0, 2), "end": round(min(DUR, s0 + 2.6), 2), "duration": 2.5, "visual": "Number card (big figure + label)", "category": "graphic: statistic", "search": "",
                     "source": "card", "importance": "important", "transition": "scale-in", "note": "needs the exact figure, its source and the date from the user; nothing is invented"})
    i += 1
hits.sort(key=lambda h: -(h["importance"] == "important") * 1000 - h["duration"])
chosen = []; total = 0.0
for h in sorted(hits, key=lambda h: h["start"]):
    if any(abs(h["start"] - c["start"]) < 3.5 + c["duration"] * 0 or (h["start"] < c["end"] + 3.5 and h["end"] > c["start"] - 3.5) for c in chosen):
        # keep the more important of two neighbours
        c = [c for c in chosen if h["start"] < c["end"] + 3.5 and h["end"] > c["start"] - 3.5][0]
        if h["importance"] == "important" and c["importance"] != "important": chosen.remove(c); total -= c["duration"]
        else: continue
    if h["duration"] < 1.5 or total + h["duration"] > a.max_share * DUR: continue
    chosen.append(h); total += h["duration"]
chosen.sort(key=lambda h: h["start"])
for n, h in enumerate(chosen, 1): h["id"] = n
out = {"duration": round(DUR, 2), "broll_seconds": round(total, 1), "share": round(total / DUR, 2), "suggestions": chosen}
(P / "broll_suggestions.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(f"{len(chosen)} suggestions, {total:.1f} s of {DUR:.0f} s ({total / DUR:.0%}) -> broll_suggestions.json")
for h in chosen: print(f"  #{h['id']} {h['start']:6.2f}-{h['end']:6.2f} {h['importance']:9s} {h['category']:26s} | {h['transcript'][:60]}")
