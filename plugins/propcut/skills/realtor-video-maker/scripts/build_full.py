#!/usr/bin/env python3
"""Zoomwave v4 full-length builder (config in-file). Usage: build_full.py <outdir> --faces faces.json"""
import argparse, json, pathlib, glob, os
from fontTools.ttLib import TTFont
p=argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--faces",required=True)
p.add_argument("--accent",default="#E040FB"); p.add_argument("--accent2",default="#FFE600"); p.add_argument("--display",default="Archivo Black")
p.add_argument("--display-file",help="font file (ttf/otf/woff2) for the primary font, e.g. uploads/fonts/X.ttf from the realtor's computer")
p.add_argument("--secondary",default="Playfair Display"); p.add_argument("--secondary-file")
p.add_argument("--headtop",type=int,default=240); p.add_argument("--overlap",type=int,default=18); a=p.parse_args()
DUR=40.75
FACES=[f for f in json.load(open(a.faces)) if f["box"]]
FACE_TOP=min(f["box"][1] for f in FACES)
TOPSAFE,MARGIN,FACE_MARGIN,CHEST_BOTTOM=120,90,28,1500
BASELINE=min(a.headtop+a.overlap,FACE_TOP-8)
fdir=pathlib.Path.home()/".cache/hyperframes/fonts"/a.display.lower().replace(" ","-")
def metrics(text):
    files = [a.display_file] if a.display_file else sorted(glob.glob(str(fdir/"*.woff2")),key=os.path.getsize,reverse=True)
    for f in files:
        t=TTFont(f); cm=t.getBestCmap()
        if all(ord(c) in cm for c in set(text)):
            hm=t["hmtx"]; u=t["head"].unitsPerEm
            return sum(hm[cm[ord(c)]][0] for c in text)/u, t["hhea"].ascent/u, -t["hhea"].descent/u, (getattr(t["OS/2"],"sCapHeight",0) or .7*u)/u
    raise SystemExit("font lacks glyphs for "+text)
import subprocess, numpy as np
def head_top(t):
    """top of the head (px, 1920 frame) from the alpha cutout at time t"""
    raw=subprocess.run(["ffmpeg","-v","error","-c:v","libvpx-vp9","-ss",str(max(0,t)),"-i",str(pathlib.Path(a.out)/"assets/cutout_hook.webm"),"-frames:v","1","-vf","scale=270:480","-pix_fmt","rgba","-f","rawvideo","-"],capture_output=True).stdout
    al=np.frombuffer(raw,dtype=np.uint8).reshape(480,270,4)[:,:,3][:,70:200]
    return int(np.where((al>128).sum(1)>=4)[0][0])*4
def frects(s,e):
    return [(f["box"][0]-FACE_MARGIN,f["box"][1]-FACE_MARGIN,f["box"][0]+f["box"][2]+FACE_MARGIN,f["box"][1]+f["box"][3]*1.05+FACE_MARGIN) for f in FACES if s-.3<=f["t"]<=e+.3]
def hit(r,fs): return any(not(r[2]<=f[0] or r[0]>=f[2] or r[3]<=f[1] or r[1]>=f[3]) for f in fs)
# ---------- script: (text,start,end,color,mode,connector,accent)
WORDS=[("HIGH YIELD",1.0,2.3,"white","behind",None,None),
       ("IN 2026!",2.3,3.0,"A","behind",None,None),
       ("VARO",7.6,8.4,"white","front",None,None),
       ("5% APY",8.4,9.6,"A","front","advertises",None),
       ("$5,000",10.4,12.0,"B","front","only on your first",None),
       ("CIT",22.5,24.6,"B","front","accounts like",None),
       ("THE MOVE",30.5,31.7,"white","front",None,None),
       ("QUALIFY",33.3,35.4,"B","front","actually",None),
       ("17 OPTIONS",36.0,37.9,"A","front","I break down","full breakdown on YouTube")]
SPLITS=[dict(kind="card",src="v_apy",s=3.9,e=6.6),
        dict(kind="photo",src="photo_money",s=17.3,e=21.4,cap="ABOVE $5K = LOWER RATE")]   # scene 6 = the realtor's own photo (brief label "Money photo")
FULLS=[dict(kind="vid",src="broll_phone",s=12.3,e=16.8,caps=[("$1,000+ DIRECT DEPOSITS",13.0,15.0),("POSITIVE BALANCE",15.2,16.7)]),
       dict(kind="vid",src="broll_cliff",s=25.2,e=30.1,caps=[("STRONG RATE&hellip;",25.6,27.6),("FALLS OFF A CLIFF",28.4,30.0)]),
       dict(kind="card",src="v_cta",s=38.0,e=DUR)]
FLASH=[3.9,6.6,9.7,12.3,16.8,17.3,21.4,25.2,30.1,38.0]
# zoom emphasis on the A-roll: (kind, start, end, scale). They always end at scale 1.0 before any front word or connector appears
ZOOMS=[("in",3.05,3.85,1.12),("out",6.6,7.2,1.13),("out",9.7,10.3,1.14),("pulse",21.45,22.1,1.10),("pulse",31.85,32.9,1.12)]
BW=400 if a.display in("Archivo Black","League Gothic") else 800
els=[];js=[];log=[];EV=[]   # EV = sound events for mix_audio.py
for i,(txt,s,e,col,mode,small,acc) in enumerate(WORDS,1):
    w,asc,desc,cap=metrics(txt); cls={"white":"cw","A":"cA","B":"cB"}[col]; fr=frects(s,e)
    if mode=="behind":
        ht=sum(head_top(t) for t in (s,(s+e)/2,e-.05))/3; BL=round(ht+12)
        assert BL<=min(f[1] for f in fr)+FACE_MARGIN
        fs=round(min((BL-90)/cap,(1080-2*MARGIN)/w)); top=round(BL-fs*((1-(asc+desc))/2+asc))
        els.append(f'<div id="h{i}" class="hero {cls} clip" data-start="{s}" data-duration="{round(e-s,2)}" data-track-index="{10+i}" style="top:{top}px;font-size:{fs}px">{txt}</div>'); log.append((txt,f"behind, head top ~{ht:.0f}",fs))
    else:
        zt=max(f[3] for f in fr)+4; sh=96 if small else 0
        fs=round(min((CHEST_BOTTOM-zt-sh)/cap,(1080-2*MARGIN)/w)); assert fs>=90,f"no room for {txt}"
        top=round(CHEST_BOTTOM-fs*((1-(asc+desc))/2+asc)); rect=(540-w*fs/2,CHEST_BOTTOM-cap*fs-sh,540+w*fs/2,CHEST_BOTTOM)
        assert not hit(rect,fr),f"{txt} covers face"
        els.append(f'<div id="h{i}" class="hero front {cls} clip" data-start="{s}" data-duration="{round(e-s,2)}" data-track-index="{10+i}" style="top:{top}px;font-size:{fs}px">{txt}</div>'); log.append((txt,f"front zone {zt:.0f}",fs))
        if small:
            els.append(f'<div id="s{i}" class="small clip" data-start="{round(s-.33,2)}" data-duration="{round(e-s+.33,2)}" data-track-index="{40+i}" style="left:{round(540-w*fs/2)}px;top:{round(CHEST_BOTTOM-cap*fs-88)}px">{small}</div>'); js.append(f'conn("#s{i}",{round(s-.33,2)});'); EV.append({"t":round(s-.33,2),"cat":"connector"})
        if acc:
            els.append(f'<div id="a{i}" class="small serif cB clip" data-start="{round(s+.3,2)}" data-duration="{round(e-s-.3,2)}" data-track-index="{60+i}" style="right:{max(40,round(540-w*fs/2))}px;top:{CHEST_BOTTOM+56}px;font-size:56px">{acc}</div>'); js.append(f'acc("#a{i}",{round(s+.3,2)});'); EV.append({"t":round(s+.3,2),"cat":"connector"})
    EV.append({"t":s,"cat":"word"})
    js.append(f'hero("#h{i}",{s},{-2 if i%2 else 1},{round(e-s,2)});')
cards=[];vids=[];fulls=[];caps=[]
for k,d0 in enumerate(SPLITS,1):
    s0,e0=d0["s"],d0["e"]; d=round(e0-s0,2)
    if d0["kind"]=="card":
        cards.append(f'<div id="card{k}" class="card clip" data-start="{s0}" data-duration="{d}" data-track-index="{80+k}"></div><video id="cv{k}" class="cardv clip" src="assets/{d0["src"]}.webm" muted playsinline data-start="{s0}" data-duration="{d}" data-track-index="{82+k}"></video>')
        js.append(f'card({k},{s0},{d});'); EV.append({"t":round(s0+.1,2),"cat":"card"})
    elif d0["kind"]=="photo":
        cards.append(f'<img id="bv{k}" class="bvs clip" src="assets/{d0["src"]}.jpg" data-start="{s0}" data-duration="{d}" data-track-index="{80+k}">')
        caps.append(f'<div id="bc{k}" class="bcap clip" data-start="{round(s0+.5,2)}" data-duration="{round(d-.5,2)}" data-track-index="{70+k}" style="top:740px">{d0["cap"]}</div>')
        js.append(f'vsplit({k},{s0},{d});pop("#bc{k}",{round(s0+.5,2)});'); EV.append({"t":round(s0+.5,2),"cat":"caption"})
    else:
        cards.append(f'<video id="bv{k}" class="bvs clip" src="assets/{d0["src"]}.mp4" muted playsinline data-start="{s0}" data-duration="{d}" data-track-index="{80+k}"></video>')
        caps.append(f'<div id="bc{k}" class="bcap clip" data-start="{round(s0+.5,2)}" data-duration="{round(d-.5,2)}" data-track-index="{70+k}" style="top:740px">{d0["cap"]}</div>')
        js.append(f'vsplit({k},{s0},{d});pop("#bc{k}",{round(s0+.5,2)});'); EV.append({"t":round(s0+.5,2),"cat":"caption"})
    vids.append(f'<video id="sv{k}" class="splitv clip" src="assets/aroll_full.mp4" muted playsinline data-start="{s0}" data-duration="{d}" data-media-start="{s0}" data-track-index="{85+k}"></video><div id="seam{k}" class="seam clip" data-start="{s0}" data-duration="{d}" data-track-index="{90+k}"></div>')
for k,d0 in enumerate(FULLS,1):
    s0,e0=d0["s"],d0["e"]; d=round(e0-s0,2)
    if d0["kind"]=="card":
        fulls.append(f'<div id="full{k}" class="full clip" data-start="{s0}" data-duration="{d}" data-track-index="{95+k}"><div class="glow"></div></div><video id="fv{k}" class="fullv clip" src="assets/{d0["src"]}.webm" muted playsinline data-start="{s0}" data-duration="{d}" data-track-index="{100+k}"></video>')
        js.append(f'full({k},{s0},{d});'); EV.append({"t":round(s0+.1,2),"cat":"cta" if e0>=DUR-.1 else "card"})
    else:
        fulls.append(f'<video id="fb{k}" class="fullb clip" src="assets/{d0["src"]}.mp4" muted playsinline data-start="{s0}" data-duration="{d}" data-track-index="{95+k}"></video>')
        js.append(f'bfull({k},{s0},{d});')
        for j,(tx,cs,ce) in enumerate(d0["caps"]):
            caps.append(f'<div id="fc{k}_{j}" class="bcap clip" data-start="{cs}" data-duration="{round(ce-cs,2)}" data-track-index="{60+k*3+j}" style="top:1250px">{tx}</div>')
            js.append(f'pop("#fc{k}_{j}",{cs});'); EV.append({"t":cs,"cat":"caption"})
zj=[]
EV+=[{"t":t,"cat":"transition"} for t in FLASH]+[{"t":z[1],"cat":"zoom"} for z in ZOOMS]
for kind,t0,t1,sc in ZOOMS:
    if kind=="in": zj.append(f'tl.fromTo("#aroll",{{scale:1}},{{scale:{sc},duration:.3,ease:"power3.out"}},{t0});')
    elif kind=="out": zj.append(f'tl.fromTo("#aroll",{{scale:{sc}}},{{scale:1,duration:{round(t1-t0,2)},ease:"power2.out"}},{t0});')
    else:
        zj.append(f'tl.fromTo("#aroll",{{scale:1}},{{scale:{sc},duration:.25,ease:"power3.out"}},{t0});tl.to("#aroll",{{scale:1,duration:{round(t1-t0-.25-.05,2)},ease:"power2.inOut"}},{round(t0+.3,2)});')
zj.append('tl.set("#aroll",{scale:1},4.0);')
js+=zj
import shutil
def face(fam,path):
    """copy the realtor's own font file into the project and declare it; only bundled fonts resolve by name otherwise"""
    if not path: return ""
    d=pathlib.Path(a.out)/"assets/fonts"; d.mkdir(parents=True,exist_ok=True); shutil.copy(path,d/pathlib.Path(path).name)
    return f"@font-face{{font-family:'{fam}';src:url('assets/fonts/{pathlib.Path(path).name}');font-weight:100 900}}"
FONTFACE=face(a.display,a.display_file)+face(a.secondary,a.secondary_file)
CSS=f"""
{FONTFACE}
:root{{--accent:{a.accent};--accent2:{a.accent2};--fd:'{a.display}',sans-serif;--fb:'Inter',sans-serif}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:#000}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:var(--fb);color:#fff}}
#aroll{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:1}}
#cut{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:3}}
.splitv{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:6;clip-path:inset(270px 0 690px 0)}}
.card{{position:absolute;left:0;top:0;width:1080px;height:960px;z-index:5;background:linear-gradient(160deg,#0a1a12,#0c2a1a);overflow:hidden}}
.cardv{{position:absolute;left:101px;top:0;width:878px;height:960px;z-index:5;object-fit:contain}}
.glow{{position:absolute;inset:0;background:radial-gradient(circle at 50% 45%,rgba(57,255,60,.22),transparent 62%)}}
.seam{{position:absolute;left:0;top:956px;width:1080px;height:8px;background:#39FF3C;box-shadow:0 0 20px #39FF3C;z-index:8}}
.full{{position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:7;background:linear-gradient(160deg,#07140d,#0b2a1a);overflow:hidden}}
.fullv{{position:absolute;left:0;top:370px;width:1080px;height:1180px;z-index:8;object-fit:contain}}
.bvs{{position:absolute;left:0;top:0;width:1080px;height:960px;object-fit:cover;z-index:5}}
.fullb{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:7}}
.bcap{{position:absolute;left:60px;width:960px;text-align:center;z-index:12;font-family:var(--fd);font-size:60px;font-weight:{BW};line-height:1.1;color:#07240f;background:#B6FF2E;border-radius:70px;padding:26px 20px;box-shadow:0 0 30px rgba(182,255,46,.6)}}
#aroll{{transform-origin:50% 30%}}
.hero{{position:absolute;left:0;width:1080px;text-align:center;z-index:2;font-family:var(--fd);line-height:1;white-space:nowrap;font-weight:{BW}}}
.front{{z-index:12}}
.small{{position:absolute;z-index:12;font-weight:300;font-size:50px;letter-spacing:.02em;color:#fff;text-shadow:0 3px 16px rgba(0,0,0,.85)}}
.serif{{font-family:'{a.secondary}',serif;font-style:italic;font-weight:700}}
.cw{{color:#fff;text-shadow:0 0 26px rgba(255,255,255,.45)}}
.cA{{color:var(--accent);text-shadow:0 0 34px var(--accent),0 0 8px var(--accent)}}
.cB{{color:var(--accent2);text-shadow:0 0 34px var(--accent2),0 0 8px var(--accent2)}}
#flash{{position:absolute;inset:0;background:#fff;z-index:30;opacity:0}}
"""
JS=f"""
const tl=gsap.timeline({{paused:true}});
tl.set("#flash",{{opacity:0}},0);
{json.dumps(FLASH)}.forEach(t=>{{tl.to("#flash",{{opacity:.5,duration:.06,ease:"power1.out"}},Math.max(0,t-.04));tl.to("#flash",{{opacity:0,duration:.2,ease:"power2.in"}},t+.02);}});
function conn(id,t){{tl.fromTo(id,{{opacity:0,y:14}},{{opacity:1,y:0,duration:.12,ease:"power2.out"}},t);}}
function acc(id,t){{tl.fromTo(id,{{opacity:0,x:-40,filter:"blur(8px)"}},{{opacity:1,x:0,filter:"blur(0px)",duration:.2,ease:"power4.out"}},t);}}
function hero(id,t,rot,d){{
  tl.fromTo(id,{{opacity:0,scale:1.45,y:22,filter:"blur(14px)",rotate:rot*2}},{{opacity:1,scale:1,y:0,filter:"blur(0px)",rotate:rot,duration:.16,ease:"power4.out"}},t);
  tl.to(id,{{scale:1.04,duration:Math.max(.1,d-.22),ease:"none"}},t+.16);
}}
function pop(id,t){{tl.fromTo(id,{{opacity:0,scale:.6,y:30}},{{opacity:1,scale:1,y:0,duration:.35,ease:"back.out(2.2)"}},t);}}
function vsplit(k,t,d){{
  tl.set("#sv"+k,{{y:690}},0);
  tl.fromTo("#bv"+k,{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power3.out"}},t);
}}
function bfull(k,t,d){{
  tl.fromTo("#fb"+k,{{scale:1.3,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power3.out"}},t);
  tl.to("#fb"+k,{{scale:1.1,duration:Math.max(.2,d-.5),ease:"none"}},t+.32);
}}
function card(k,t,d){{
  tl.set("#sv"+k,{{y:690}},0);
  tl.fromTo("#card"+k,{{opacity:0}},{{opacity:1,duration:.2,ease:"power2.out"}},t);
  tl.fromTo("#cv"+k,{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power3.out"}},t);
}}
function full(k,t,d){{
  tl.fromTo("#full"+k,{{opacity:0}},{{opacity:1,duration:.2,ease:"power2.out"}},t);
  tl.fromTo("#fv"+k,{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"power3.out"}},t);
}}
{chr(10).join(js)}
window.__timelines={{}};window.__timelines["main"]=tl;tl.seek(0);
"""
out=pathlib.Path(a.out)
BED=f'<audio id="bed" src="assets/bed.wav" data-start="0" data-duration="{DUR}" data-track-index="120" data-volume="1"></audio>' if (out/"assets/bed.wav").exists() else ''
H=f"""<!doctype html><html lang="en"><head><meta charset="UTF-8"/><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
<video id="aroll" class="clip" src="assets/aroll_full.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{DUR}" data-track-index="0"></video>
<video id="cut" class="clip" src="assets/cutout_hook.webm" muted playsinline data-start="0" data-duration="3" data-track-index="1"></video>
{chr(10).join(cards)}
{chr(10).join(vids)}
{chr(10).join(fulls)}
{chr(10).join(els)}
{chr(10).join(caps)}
{BED}
<div id="flash" class="clip" data-start="0" data-duration="{DUR}" data-track-index="99"></div>
</div>
<script>{JS}</script></body></html>"""
out.mkdir(parents=True,exist_ok=True); (out/"sfx_events.json").write_text(json.dumps(sorted(EV,key=lambda e:e["t"]),indent=1)); (out/"index.html").write_text(H,encoding="utf-8")
for r in log: print(r)
print("wrote",out/"index.html")
