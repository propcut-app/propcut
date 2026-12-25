#!/usr/bin/env python3
"""Zoomwave v4: speaker keeps original size/framing. Only the HOOK words sit BEHIND the speaker at the top of the head;
all later words are placed IN FRONT, automatically in the free zone below the chin, and verified not to touch the face.
Usage: build_zoomwave.py <outdir> --faces faces.json [--headtop 240] [--accent HEX] [--accent2 HEX] [--display "Archivo Black"]
Assets in <outdir>/assets: aroll_demo.mp4 (A-roll + audio), cutout_demo.webm (alpha cutout of it), broll_full.jpg
"""
import argparse, json, pathlib, glob, os
from fontTools.ttLib import TTFont
p=argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--faces",required=True)
p.add_argument("--headtop",type=int,default=240); p.add_argument("--overlap",type=int,default=18)
p.add_argument("--accent",default="#E040FB"); p.add_argument("--accent2",default="#FFE600")
p.add_argument("--display",default="Archivo Black"); a=p.parse_args()
faces=[f["box"] for f in json.load(open(a.faces)) if f["box"]]
FACE_TOP=min(b[1] for b in faces)
TOPSAFE=120; MARGIN=40
BASELINE=min(a.headtop+a.overlap, FACE_TOP-8)       # bottom of the letters: tucked behind the hair, above the face
fdir=pathlib.Path.home()/".cache/hyperframes/fonts"/a.display.lower().replace(" ","-")
def load_font(chars):
    for f in sorted(glob.glob(str(fdir/"*.woff2")),key=os.path.getsize,reverse=True):
        t=TTFont(f); cm=t.getBestCmap()
        if all(ord(c) in cm for c in chars): return t
    return None
def metrics(text):
    t=load_font(set(text))
    if not t: return None
    cm=t.getBestCmap(); hm=t["hmtx"]; u=t["head"].unitsPerEm
    w=sum(hm[cm[ord(c)]][0] for c in text)/u
    asc=t["hhea"].ascent/u; desc=-t["hhea"].descent/u; cap=(getattr(t["OS/2"],"sCapHeight",0) or 0.7*u)/u
    return w,asc,desc,cap
def place(text):
    m=metrics(text)
    if not m:
        fs=190; return fs,round(BASELINE-fs*0.8),None
    w,asc,desc,cap=m
    fs=round(min((BASELINE-TOPSAFE)/cap,(1080-2*MARGIN)/w))
    half=(1-(asc+desc))/2; top=BASELINE-fs*(half+asc)
    return fs,round(top),round(w*fs)
# (text, start, end, color, mode, small-line-above)   mode: behind = hook behind the head, front = auto zone in front
words=[("VARO",0.14,0.88,"white","behind",None),("5% APY",0.88,2.2,"A","behind",None),
       ("$1,000",5.08,6.2,"B","front","must receive")]
ACCENTS=[("direct deposit",5.45,6.2)]      # serif italic accent word, same front zone
FACE_PAD_BOTTOM=1.15                       # Haar box ends above the chin: real face bottom ~ y + 1.15*h
CHEST_BOTTOM=1500                          # keep above the platform bottom UI
FACE_MARGIN=28
def face_rects(s,e):
    out=[]
    for f in json.load(open(a.faces)):
        if f["box"] and s-0.3<=f["t"]<=e+0.3:
            x,y,w,h=f["box"]; out.append((x-FACE_MARGIN,y-FACE_MARGIN,x+w+FACE_MARGIN,y+h*FACE_PAD_BOTTOM+FACE_MARGIN))
    return out
def overlaps(r,faces): return any(not(r[2]<=f[0] or r[0]>=f[2] or r[3]<=f[1] or r[1]>=f[3]) for f in faces)
DUR=9.0
BW=400 if a.display in ('Archivo Black','League Gothic') else 800
CSS=f"""
:root{{--accent:{a.accent};--accent2:{a.accent2};--fd:'{a.display}',sans-serif;--fb:'Inter',sans-serif}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:#000}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:var(--fb);color:#fff}}
#aroll{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:1}}
#cut{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:3}}
#splitv{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:6;clip-path:inset(270px 0 690px 0)}}
#card{{position:absolute;left:0;top:0;width:1080px;height:960px;z-index:5;background:#0c1424;overflow:hidden}}
#seam{{position:absolute;left:0;top:956px;width:1080px;height:8px;background:var(--accent);z-index:8}}
#bfull{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:7}}
.hero{{position:absolute;left:0;width:1080px;text-align:center;z-index:2;font-family:var(--fd);line-height:1;white-space:nowrap;font-weight:{BW}}}
.front{{z-index:12}}
.small{{position:absolute;z-index:12;font-family:var(--fb);font-weight:300;font-size:50px;letter-spacing:.02em;color:#fff;text-shadow:0 3px 16px rgba(0,0,0,.85)}}
.serif{{font-family:'Playfair Display',serif;font-style:italic;font-weight:700}}
.cw{{color:#fff;text-shadow:0 0 26px rgba(255,255,255,.45)}}
.cA{{color:var(--accent);text-shadow:0 0 34px var(--accent),0 0 8px var(--accent)}}
.cB{{color:var(--accent2);text-shadow:0 0 34px var(--accent2),0 0 8px var(--accent2)}}
#cardn{{position:absolute;left:0;width:1080px;text-align:center;top:290px;font-family:var(--fd);font-size:170px;color:var(--accent2);text-shadow:0 0 30px var(--accent2);font-weight:{BW}}}
#cardc{{position:absolute;left:0;width:1080px;text-align:center;top:700px;font-weight:700;font-size:54px;opacity:.92}}
#flash{{position:absolute;inset:0;background:#fff;z-index:30;opacity:0}}
"""
els=[];js=[];report=[]
for i,(txt,s0,e0,col,mode,small) in enumerate(words,1):
    cls={"white":"cw","A":"cA","B":"cB"}[col]
    faces_w=face_rects(s0,e0)
    if mode=="behind":
        fs,top,w=place(txt)
        # behind words may pass behind the hair, but the letters' bottom must stay above the face
        assert BASELINE<=min(f[1] for f in faces_w)+FACE_MARGIN, "behind word would reach the face"
        els.append(f'<div id="h{i}" class="hero {cls} clip" data-start="{s0}" data-duration="{round(e0-s0,2)}" data-track-index="{5+i}" style="top:{top}px;font-size:{fs}px">{txt}</div>')
        report.append((txt,"behind head",fs))
    else:
        w,asc,desc,cap=metrics(txt)
        zone_top=max(f[3] for f in faces_w)+4            # first free pixel below the (padded) face
        zone_bot=CHEST_BOTTOM
        small_h=96 if small else 0
        fs=round(min((zone_bot-zone_top-small_h)/cap,(1080-2*MARGIN)/w))
        assert fs>=90, f"no room in front of the speaker for {txt!r} (zone {zone_top:.0f}-{zone_bot})"
        half=(1-(asc+desc))/2; top=round(zone_bot-fs*(half+asc))
        rect=(540-w*fs/2, zone_bot-cap*fs-small_h, 540+w*fs/2, zone_bot)
        assert not overlaps(rect,faces_w), f"{txt!r} would cover the face"
        els.append(f'<div id="h{i}" class="hero front {cls} clip" data-start="{s0}" data-duration="{round(e0-s0,2)}" data-track-index="{5+i}" style="top:{top}px;font-size:{fs}px">{txt}</div>')
        if small:
            sy=round(zone_bot-cap*fs-88)
            els.append(f'<div id="s{i}" class="small clip" data-start="{round(s0-0.33,2)}" data-duration="{round(e0-s0+0.33,2)}" data-track-index="{30+i}" style="left:{round(540-w*fs/2)}px;top:{sy}px">{small}</div>')
            js.append(f'connector("#s{i}",{round(s0-0.33,2)});')
        report.append((txt,f"front zone {zone_top:.0f}-{zone_bot}",fs))
    js.append(f'hero("#h{i}",{s0},{-2 if i%2 else 1},{round(e0-s0,2)});')
for j,(txt,s0,e0) in enumerate(ACCENTS,1):
    last=[w for w in words if w[4]=="front"][-1]
    w,asc,desc,cap=metrics(last[0])
    hero_fs=[r for r in report if r[0]==last[0]][0][2]
    row_y=round(CHEST_BOTTOM-cap*hero_fs-92)
    els.append(f'<div id="a{j}" class="small serif cB clip" data-start="{s0}" data-duration="{round(e0-s0,2)}" data-track-index="{40+j}" style="right:{round(540-w*hero_fs/2)}px;top:{CHEST_BOTTOM+56}px;font-size:56px">{txt}</div>')
    js.append(f'accent("#a{j}",{s0});')
for r in report: print(f"{r[0]!r}: {r[1]}, font {r[2]}px")
H=f"""<!doctype html><html lang="en"><head><meta charset="UTF-8"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
<video id="aroll" class="clip" src="assets/aroll_demo.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{DUR}" data-track-index="0"></video>
<video id="cut" class="clip" src="assets/cutout_demo.webm" muted playsinline data-start="0" data-duration="{DUR}" data-track-index="1"></video>
<div id="card" class="clip" data-start="2.2" data-duration="2.4" data-track-index="2"><div id="cardn">$5,000</div><div id="cardc">only on your first</div></div>
<video id="splitv" class="clip" src="assets/aroll_demo.mp4" muted playsinline data-start="2.2" data-duration="2.4" data-media-start="2.2" data-track-index="3"></video>
<div id="seam" class="clip" data-start="2.2" data-duration="2.4" data-track-index="4"></div>
<img id="bfull" class="clip" src="assets/broll_full.jpg" data-start="6.2" data-duration="2.2" data-track-index="5"/>
{chr(10).join(els)}
<div id="flash" class="clip" data-start="0" data-duration="{DUR}" data-track-index="20"></div>
</div>
<script>
const tl=gsap.timeline({{paused:true}});
tl.set("#splitv",{{y:690}},0); tl.set("#flash",{{opacity:0}},0);
[2.2,4.6,6.2,8.4].forEach(t=>{{tl.to("#flash",{{opacity:.5,duration:.06,ease:"power1.out"}},t-.04);tl.to("#flash",{{opacity:0,duration:.2,ease:"power2.in"}},t+.02);}});
tl.fromTo("#card",{{scale:1.3,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power3.out"}},2.2);
tl.fromTo("#bfull",{{scale:1.35,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power3.out"}},6.2);
tl.to("#bfull",{{scale:1.08,duration:1.9,ease:"none"}},6.5);
tl.fromTo("#cardn",{{opacity:0,scale:.6,rotate:-6}},{{opacity:1,scale:1,rotate:-2,duration:.4,ease:"back.out(2)"}},2.45);
tl.fromTo("#cardc",{{opacity:0,y:20}},{{opacity:.92,y:0,duration:.3,ease:"power2.out"}},2.8);
function connector(id,t){{tl.fromTo(id,{{opacity:0,y:14}},{{opacity:1,y:0,duration:.12,ease:"power2.out"}},t);}}
function accent(id,t){{tl.fromTo(id,{{opacity:0,x:-40,filter:"blur(8px)"}},{{opacity:1,x:0,filter:"blur(0px)",duration:.2,ease:"power4.out"}},t);}}
function hero(id,t,rot,d){{
  tl.fromTo(id,{{opacity:0,scale:1.45,y:22,filter:"blur(14px)",rotate:rot*2}},{{opacity:1,scale:1,y:0,filter:"blur(0px)",rotate:rot,duration:.16,ease:"power4.out"}},t);
  tl.to(id,{{scale:1.04,duration:Math.max(.1,d-.2),ease:"none"}},t+.16);
}}
{chr(10).join(js)}
window.__timelines={{}};window.__timelines["main"]=tl;tl.seek(0);
</script></body></html>"""
out=pathlib.Path(a.out); out.mkdir(parents=True,exist_ok=True); (out/"index.html").write_text(H,encoding="utf-8"); print("wrote",out/"index.html")
