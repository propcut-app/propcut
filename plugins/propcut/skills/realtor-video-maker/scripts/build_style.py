#!/usr/bin/env python3
"""Generate a HyperFrames index.html for a realtor/finance reel in one of the preset styles.
Usage: build_style.py <style> <outdir> [--accent HEX] [--accent2 HEX] [--display FONT] [--body FONT]
styles: zoomwave | cleantypo
Expects <outdir>/assets/aroll_demo.mp4 and <outdir>/assets/broll_full.jpg
"""
import sys, argparse, pathlib
p=argparse.ArgumentParser(); p.add_argument("style"); p.add_argument("out")
p.add_argument("--accent",default=None); p.add_argument("--accent2",default=None)
p.add_argument("--display",default=None); p.add_argument("--body",default="Inter")
a=p.parse_args()
Z=a.style=="zoomwave"
accent=a.accent or ("#E040FB" if Z else "#D6FF3D")
accent2=a.accent2 or ("#FFE600" if Z else "#FFFFFF")
display=a.display or "Archivo Black"
body=a.body
DUR=9.0
# segment boundaries (seconds): A 0-2.2 | split 2.2-4.6 | A 4.6-6.2 | full b-roll 6.2-8.4 | A 8.4-9
CSS=f"""
:root{{--accent:{accent};--accent2:{accent2};--fd:'{display}',sans-serif;--fb:'{body}',sans-serif;--ink:#fff}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:#000}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:var(--fb);color:var(--ink)}}
#aroll{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:1}}
#bfull{{position:absolute;left:0;top:0;width:1080px;height:1920px;object-fit:cover;z-index:6}}
#card{{position:absolute;left:0;top:0;width:1080px;height:960px;z-index:5;background:#0c1424;overflow:hidden}}
#seam{{position:absolute;left:0;top:956px;width:1080px;height:8px;background:var(--accent);z-index:7}}
.kick{{position:absolute;left:90px;width:900px;text-align:left;font-family:var(--fb);font-weight:700;font-size:54px;letter-spacing:.01em;z-index:12;text-shadow:0 4px 22px rgba(0,0,0,.7)}}
.big{{position:absolute;left:90px;width:900px;font-family:var(--fd);line-height:.95;z-index:12}}
#flash{{position:absolute;inset:0;background:#fff;z-index:30;opacity:0}}
#bar{{position:absolute;left:0;top:0;width:1080px;height:1920px;background:var(--accent);z-index:29;}}
"""
WD=400 if display in ('Archivo Black','League Gothic') else 800
if Z:
    CSS+=f"""
#k1{{top:560px}} #k1 b{{font-family:var(--fd);font-size:210px;font-weight:400;color:var(--accent);text-shadow:0 0 36px var(--accent),0 0 8px var(--accent);display:block;line-height:.95}}
#k2{{top:720px;font-family:'Playfair Display',serif;font-style:italic;font-weight:700;font-size:92px;color:var(--accent2);text-shadow:0 0 30px var(--accent2)}}
#k3 b{{font-family:var(--fd);font-weight:400;font-size:170px;color:var(--ink);display:block}}
.stk{{position:absolute;left:180px;top:270px;width:720px;height:420px;border:8px dashed #fff;border-radius:34px;z-index:3;background:#0a1426;display:flex;align-items:center;justify-content:center;font-family:var(--fd);font-size:150px;color:var(--accent2);text-shadow:0 0 28px var(--accent2)}}
.cap2{{position:absolute;left:0;width:1080px;text-align:center;top:730px;font-family:var(--fb);font-weight:700;font-size:56px;z-index:3;color:#fff;opacity:.92}}
.chip{{position:absolute;left:150px;width:780px;padding:30px 40px;border-radius:26px;background:rgba(20,20,24,.78);border:2px solid rgba(255,255,255,.25);font-family:var(--fb);font-weight:700;font-size:50px;z-index:12;display:flex;gap:26px;align-items:center}}
.chip i{{font-style:normal;color:#ff4d4d;font-size:60px}}
"""
else:
    CSS+=f"""
#k1{{top:900px}} #k1 small{{display:block;font-family:var(--fb);font-weight:300;font-size:54px;text-shadow:0 4px 20px rgba(0,0,0,.7);margin-bottom:8px}}
#k1 b{{font-family:var(--fd);font-size:190px;font-weight:400;color:var(--accent);text-shadow:0 0 30px color-mix(in srgb,var(--accent) 55%,transparent),0 6px 24px rgba(0,0,0,.6);display:block;line-height:.95;letter-spacing:-.01em}}
#k3{{top:860px}} #k3 small{{display:block;font-family:var(--fb);font-weight:300;font-size:50px;text-shadow:0 4px 20px rgba(0,0,0,.7)}}
#k3 b{{font-family:var(--fd);font-size:160px;font-weight:400;color:var(--accent);text-shadow:0 0 26px color-mix(in srgb,var(--accent) 55%,transparent);display:block;line-height:1}}
.rec{{position:absolute;z-index:12;width:60px;height:60px;border:5px solid rgba(255,255,255,.8)}}
.cap2{{position:absolute;left:0;width:1080px;text-align:center;top:760px;font-family:var(--fb);font-weight:300;font-size:54px;z-index:3;color:#fff}}
.stk{{position:absolute;left:120px;top:250px;width:840px;height:420px;border-radius:30px;z-index:3;background:rgba(255,255,255,.06);border:2px solid color-mix(in srgb,var(--accent) 70%,transparent);display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:var(--fd);font-size:160px;color:var(--accent);text-shadow:0 0 28px color-mix(in srgb,var(--accent) 50%,transparent)}}
.stk em{{font-style:normal;font-family:var(--fb);font-weight:300;font-size:46px;color:#fff;text-shadow:none;margin-top:6px}}
.chip{{position:absolute;left:130px;width:820px;padding:30px 40px;border-radius:26px;background:rgba(120,12,30,.62);border:1.5px solid rgba(255,120,120,.45);backdrop-filter:blur(10px);font-family:var(--fb);font-weight:600;font-size:48px;z-index:12;display:flex;gap:24px;align-items:center}}
.chip i{{font-style:normal;color:#ff6b6b;font-size:54px}}
#ul{{position:absolute;left:210px;top:690px;width:660px;height:6px;background:var(--accent);z-index:3;transform-origin:left;transform:scaleX(0)}}
"""
CSS+=f"#k1 b,#k3 b,#k1t,#k3t,.stk{{font-weight:{WD} !important}}\n"
if Z:
    kicks='<div id="k1" class="kick clip" data-start="0.7" data-duration="1.5" data-track-index="3" style="left:90px;top:880px;font-size:58px">Varo advertises</div>\n<div id="k1b" class="big clip" data-start="0.88" data-duration="1.32" data-track-index="3" style="top:950px"><span id="k1t" style="font-family:var(--fd);font-size:210px;color:var(--accent);text-shadow:0 0 36px var(--accent),0 0 8px var(--accent)">5% APY</span></div>'
else:
    kicks='<div id="k1" class="big clip" data-start="0.7" data-duration="1.5" data-track-index="3"><small>Varo advertises</small><b id="k1t">5% APY</b></div>'
card_inner = '<div class="stk" id="stk"><span id="stkn">$5,000</span>' + ('' if Z else '<em>first deposits only</em>') + '</div>' + ('<div class="cap2" id="cap2">only on your first</div>' if Z else '<div id="ul"></div><div class="cap2" id="cap2">rate drops above the cap</div>')
if Z:
    k3='<div id="k3" class="big clip" data-start="5.0" data-duration="1.2" data-track-index="3" style="top:900px"><b id="k3t">$1,000</b></div>\n<div id="k2" class="kick clip" data-start="5.3" data-duration="0.9" data-track-index="3" style="top:1085px;font-family:\'Playfair Display\',serif;font-style:italic;font-size:88px;color:var(--accent2);text-shadow:0 0 30px var(--accent2)">direct deposit</div>'
    chips=''
else:
    k3='<div id="k3" class="big clip" data-start="5.0" data-duration="1.2" data-track-index="3"><small>you have to receive</small><b id="k3t">$1,000</b></div>'
    chips='<div class="chip clip" id="chip1" data-start="5.4" data-duration="0.8" data-track-index="4" style="top:1120px"><i>!</i>direct deposit required</div>'
rec='' if Z else ''.join(f'<div id="rec{i}" class="rec clip" data-start="0" data-duration="{DUR}" data-track-index="9" style="{s}"></div>' for i,s in enumerate(["left:70px;top:230px;border-right:none;border-bottom:none","right:70px;top:230px;border-left:none;border-bottom:none","left:70px;bottom:560px;border-right:none;border-top:none","right:70px;bottom:560px;border-left:none;border-top:none"]))
HTML=f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8"/>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
<video id="aroll" class="clip" src="assets/aroll_demo.mp4" data-start="0" data-duration="{DUR}" data-track-index="0" data-has-audio="true" playsinline></video>
<div id="card" class="clip" data-start="2.2" data-duration="2.4" data-track-index="1">{card_inner}</div>
<div id="seam" class="clip" data-start="2.2" data-duration="2.4" data-track-index="2"></div>
<img id="bfull" class="clip" src="assets/broll_full.jpg" data-start="6.2" data-duration="2.2" data-track-index="1" />
{kicks}
{k3}
{chips}
{rec}
{"" if Z else f'<div id="bar" class="clip" data-start="0" data-duration="{DUR}" data-track-index="8"></div>'}
<div id="flash" class="clip" data-start="0" data-duration="{DUR}" data-track-index="8"></div>
</div>
<script>
const tl=gsap.timeline({{paused:true}});
const A=document.getElementById('aroll');
const SPLIT=[2.2,4.6], FULL=[6.2,8.4];
"""
if Z:
    HTML+="""
// zoom-out on every A-roll segment
[[0,2.2],[4.6,6.2],[8.4,9]].forEach(([s,e])=>tl.fromTo(A,{scale:1.2,y:0,clipPath:"inset(0px 0px 0px 0px)"},{scale:1.0,duration:e-s,ease:"power2.out"},s));
// split: A-roll drops into lower half
tl.fromTo(A,{y:0,scale:1.0,clipPath:"inset(0px 0px 0px 0px)"},{y:690,clipPath:"inset(270px 0px 690px 0px)",duration:.3,ease:"power3.out",immediateRender:false},2.2);
tl.to(A,{y:0,clipPath:"inset(0px 0px 0px 0px)",scale:1.2,duration:.3,ease:"power3.in"},4.3);
// transitions: punch + flash
tl.set("#flash",{opacity:0},0);
[2.2,4.6,6.2,8.4].forEach(t=>{tl.to("#flash",{opacity:.55,duration:.06,ease:"power1.out"},t-.04);tl.to("#flash",{opacity:0,duration:.2,ease:"power2.in"},t+.02);});
tl.fromTo("#card",{scale:1.25,opacity:0},{scale:1,opacity:1,duration:.3,ease:"power3.out"},2.2);
tl.fromTo("#bfull",{scale:1.35,opacity:0},{scale:1.0,opacity:1,duration:.3,ease:"power3.out"},6.2);
tl.to("#bfull",{scale:1.08,duration:1.9,ease:"none"},6.5);
// cards
tl.fromTo("#stk",{y:60,opacity:0,rotate:-4},{y:0,opacity:1,rotate:-2,duration:.45,ease:"back.out(1.6)"},2.45);
tl.fromTo("#cap2",{opacity:0,y:20},{opacity:.92,y:0,duration:.35,ease:"power2.out"},2.8);
// kinetic words
tl.fromTo("#k1",{opacity:0,y:30},{opacity:1,y:0,duration:.3,ease:"power3.out"},.7);
tl.fromTo("#k1t",{opacity:0,scale:2.2},{opacity:1,scale:1,duration:.35,ease:"back.out(1.8)"},.9);
tl.fromTo("#k3t",{opacity:0,scale:.4,rotate:-6},{opacity:1,scale:1,rotate:-3,duration:.35,ease:"back.out(2)"},5.0);
tl.fromTo("#k2",{opacity:0,x:-50},{opacity:1,x:0,duration:.35,ease:"power3.out"},5.3);
"""
else:
    HTML+="""
// gentle push-in on A-roll segments
[[0,2.2],[4.6,6.2],[8.4,9]].forEach(([s,e])=>tl.fromTo(A,{scale:1.0,y:0,clipPath:"inset(0px 0px 0px 0px)"},{scale:1.05,duration:e-s,ease:"none"},s));
tl.fromTo(A,{y:0,scale:1.0,clipPath:"inset(0px 0px 0px 0px)"},{y:690,clipPath:"inset(270px 0px 690px 0px)",duration:.45,ease:"expo.out",immediateRender:false},2.2);
tl.to(A,{y:0,clipPath:"inset(0px 0px 0px 0px)",duration:.4,ease:"expo.in"},4.25);
// transitions: accent bar wipe + slide
tl.set("#bar",{y:1920},0);
[2.2,4.6,6.2,8.4].forEach(t=>{tl.to("#bar",{y:0,duration:.18,ease:"power3.in"},t-.2);tl.to("#bar",{y:-1920,duration:.24,ease:"power3.out"},t-.02);tl.set("#bar",{y:1920},t+.3);});
tl.fromTo("#card",{y:-960},{y:0,duration:.4,ease:"expo.out"},2.2);
tl.fromTo("#bfull",{y:1920},{y:0,duration:.45,ease:"expo.out"},6.2);
tl.to("#bfull",{scale:1.06,duration:1.8,ease:"none"},6.6);
tl.fromTo("#stk",{opacity:0,y:40},{opacity:1,y:0,duration:.5,ease:"power3.out"},2.6);
tl.fromTo("#ul",{scaleX:0},{scaleX:1,duration:.6,ease:"power3.out"},3.0);
tl.fromTo("#cap2",{opacity:0},{opacity:1,duration:.4},3.2);
tl.fromTo("#k1",{opacity:0,y:30},{opacity:1,y:0,duration:.4,ease:"power3.out"},.7);
tl.fromTo("#k1t",{opacity:0,scale:.85},{opacity:1,scale:1,duration:.4,ease:"power3.out"},.9);
tl.fromTo("#k3",{opacity:0,y:30},{opacity:1,y:0,duration:.4,ease:"power3.out"},5.0);
tl.fromTo("#chip1",{opacity:0,y:40,scale:.96},{opacity:1,y:0,scale:1,duration:.4,ease:"power3.out"},5.45);
"""
HTML+="""
window.__timelines={};window.__timelines["main"]=tl;tl.seek(0);
</script></body></html>"""
out=pathlib.Path(a.out); out.mkdir(parents=True,exist_ok=True)
(out/"index.html").write_text(HTML,encoding="utf-8"); print("wrote",out/"index.html")
