#!/usr/bin/env python3
"""Neon-glass motion-graphic cards generated in HTML (HyperFrames). Transparent 1200x1312 overlay cards.
Usage: build_cards.py <outroot>   -> <outroot>/<card>/index.html for every card in CARDS.
Card types: vs (compare two values), steps (title + rows + closing pill), stats (3 option tiles + stat strip)."""
import sys, json, pathlib
LIME="#B6FF2E"; NEON="#39FF3C"
ICON={
"building":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"><rect x="14" y="10" width="26" height="46"/><rect x="40" y="26" width="12" height="30"/><path d="M20 18h4M30 18h4M20 26h4M30 26h4M20 34h4M30 34h4M20 42h4M30 42h4M44 34h4M44 42h4M8 56h48"/></svg>',
"buildings":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"><rect x="22" y="8" width="20" height="48"/><rect x="6" y="28" width="16" height="28"/><rect x="42" y="22" width="16" height="34"/><path d="M28 16h3M34 16h3M28 24h3M34 24h3M28 32h3M34 32h3M28 40h3M34 40h3M10 36h3M10 44h3M47 30h3M47 38h3M47 46h3M2 56h60"/></svg>',
"house":'<svg viewBox="0 0 64 64" fill="#fff"><path d="M32 6 2 32h8v24h16V40h12v16h16V32h8z"/></svg>',
"key":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"><circle cx="42" cy="22" r="13"/><path d="M33 31 10 54M18 46l7 7M26 38l6 6"/></svg>',
"down":'<svg viewBox="0 0 64 64" fill="%s"><path d="M24 6h16v24h14L32 58 10 30h14z"/></svg>'%LIME,
"question":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round"><path d="M20 22c0-8 6-12 12-12s12 4 12 11c0 7-8 9-12 14v4"/><path d="M32 54v.5"/></svg>',
"coins":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round"><ellipse cx="24" cy="18" rx="16" ry="7"/><path d="M8 18v10c0 4 7 7 16 7s16-3 16-7V18M8 28v10c0 4 7 7 16 7"/><ellipse cx="42" cy="40" rx="14" ry="6"/><path d="M28 40v9c0 3 6 6 14 6s14-3 14-6v-9"/></svg>',
"chart":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 56h52M12 46V34M24 46V26M36 46V32M48 46V16"/><path d="M10 28 26 18l10 8 22-16"/></svg>',
"clipboard":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"><rect x="10" y="12" width="44" height="46" rx="6"/><rect x="22" y="5" width="20" height="12" rx="4"/><path d="M18 30l4 4 7-8M18 46l4 4 7-8M34 32h14M34 48h14"/></svg>',
"refresh":'<svg viewBox="0 0 64 64" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"><path d="M10 28a22 22 0 0 1 38-10l6 6M54 36a22 22 0 0 1-38 10l-6-6"/><path d="M54 8v16H38M10 56V40h16"/></svg>'%LIME,
"tag":'<svg viewBox="0 0 64 64" fill="%s"><path d="M6 8h24l28 28-22 22L8 30z"/><circle cx="19" cy="21" r="5" fill="#0b2a12"/></svg>'%LIME,
"calendar":'<svg viewBox="0 0 64 64" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"><rect x="8" y="12" width="48" height="44" rx="6"/><path d="M8 26h48M20 6v10M44 6v10M18 36h4M30 36h4M42 36h4M18 46h4M30 46h4M42 46h4"/></svg>',
"trend":'<svg viewBox="0 0 64 64" fill="none" stroke="%s" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 12l22 22 10-10 20 20M44 44h14V30"/></svg>'%LIME,
}
CSS="""
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1200px;height:1312px;overflow:hidden;background:transparent}
#root{position:relative;width:1200px;height:1312px;font-family:'Montserrat',sans-serif;color:#fff}
#card{position:absolute;left:40px;top:40px;width:1120px;height:1232px;border-radius:96px;border:10px solid #39FF3C;
 background:radial-gradient(circle at 50% 30%,#0f5a2a 0%,#073d1c 55%,#042612 100%);
 box-shadow:0 0 0 4px rgba(57,255,60,.25),0 0 40px 10px rgba(57,255,60,.75),0 0 110px 30px rgba(57,255,60,.35),inset 0 0 70px 8px rgba(57,255,60,.30)}
.abs{position:absolute}
.badge{position:absolute;border-radius:44px;border:5px solid #39FF3C;background:linear-gradient(160deg,#0f6a32,#06391b);box-shadow:0 0 30px rgba(57,255,60,.55),inset 0 0 24px rgba(57,255,60,.35);display:flex;align-items:center;justify-content:center}
.badge svg{width:60%;height:60%}
.num{font-weight:900;font-style:italic;font-size:150px;line-height:1}
.t{position:absolute;font-weight:900;line-height:1;white-space:nowrap;letter-spacing:-.01em}
.white{color:#fff}.lime{color:#B6FF2E}.it{font-style:italic}
.pill{position:absolute;background:#B6FF2E;color:#07240f;font-weight:800;text-align:center;border-radius:80px;box-shadow:0 0 30px rgba(182,255,46,.55);display:flex;align-items:center;justify-content:center;line-height:1.12}
.panel{position:absolute;border-radius:60px;border:4px solid rgba(57,255,60,.55);background:linear-gradient(170deg,rgba(15,100,50,.5),rgba(5,45,22,.65));box-shadow:inset 0 0 40px rgba(57,255,60,.18),0 0 24px rgba(57,255,60,.3);text-align:center}
.panel .ic{position:absolute;left:50%;top:34px;width:150px;height:130px;margin-left:-75px}
.panel .ic svg{width:100%;height:100%}
.lab{position:absolute;left:0;width:100%;font-weight:800;font-size:44px;color:#cfe8d3}
.sub{position:absolute;left:0;width:100%;font-weight:600;font-style:italic;font-size:34px;color:#b9d9bf}
.big{position:absolute;left:0;width:100%;font-weight:900;font-size:86px}
.strike{position:absolute;height:8px;opacity:.9;background:#FF3B30;border-radius:6px;transform-origin:left center;box-shadow:0 0 14px rgba(255,59,48,.8)}
.vs{position:absolute;width:130px;height:130px;border-radius:50%;border:6px solid #39FF3C;background:#06331a;box-shadow:0 0 34px rgba(57,255,60,.8),inset 0 0 24px rgba(57,255,60,.4);display:flex;align-items:center;justify-content:center;font-weight:900;font-style:italic;font-size:54px}
.row{position:absolute;left:80px;width:960px;height:130px;border-radius:40px;border:4px solid rgba(57,255,60,.6);background:rgba(10,70,34,.65);box-shadow:inset 0 0 26px rgba(57,255,60,.2);font-weight:800;font-size:50px}
.row .ri{position:absolute;left:24px;top:34px;width:80px;height:80px}.row .ri svg{width:100%;height:100%}
.row .rd{position:absolute;left:128px;top:30px;width:4px;height:90px;background:rgba(255,255,255,.4)}
.row .rt{position:absolute;left:152px;top:0;line-height:150px;white-space:nowrap}
.tile{position:absolute;top:0;width:290px;height:250px;border-radius:56px;border:5px solid #39FF3C;background:linear-gradient(165deg,#0f6a32,#06391b);box-shadow:0 0 30px rgba(57,255,60,.6),inset 0 0 26px rgba(57,255,60,.3);text-align:center}
.tile .ti{position:absolute;left:50%;top:34px;width:110px;height:100px;margin-left:-55px}.tile .ti svg{width:100%;height:100%}
.tile .tt{position:absolute;left:0;width:100%;top:142px;font-weight:900;font-size:42px;line-height:1.02}
.strip{position:absolute;border-radius:50px;border:3px solid rgba(255,255,255,.25);background:rgba(4,38,18,.7)}
.st{position:absolute;top:0;width:33.3%;height:100%;text-align:center}
.st .si{position:absolute;left:50%;top:30px;width:64px;height:58px;margin-left:-32px}.st .si svg{width:100%;height:100%}
.st .sv{position:absolute;left:0;width:100%;top:100px;font-weight:900;font-size:66px;color:#B6FF2E}
.st .sl{position:absolute;left:0;width:100%;top:182px;font-weight:500;font-size:32px;color:#e8f5ea}
"""
def vs(c):
    if c.get("l_old"):
        old_html=f'''<div class="big white" id="old" style="top:310px"><span id="oldt" style="background:linear-gradient(#FF3B30,#FF3B30) no-repeat 0 58%/0% 9px;padding:0 6px">{c["l_old"]}</span></div>
 <div class="abs" id="ar" style="left:200px;top:412px;width:60px;height:56px">{ICON["down"]}</div>'''
    else: old_html=""
    h=f'''<div class="badge" id="bd" style="left:100px;top:110px;width:190px;height:190px"><div class="num" style="font-size:{c.get("numfs",150)}px">{c["num"]}</div></div>
<div class="abs" id="dv" style="left:325px;top:118px;width:5px;height:175px;background:{LIME};box-shadow:0 0 14px {LIME}"></div>
<div class="t white" id="t1" style="left:350px;top:108px;font-size:80px">{c["t1"]}</div>
<div class="t lime" id="t2" style="left:350px;top:190px;font-size:80px">{c["t2"]}</div>
<div class="t white it" id="t3" style="left:356px;top:276px;font-size:54px;font-weight:800">{c["t3"]}</div>
<div class="pill" id="pl" style="left:95px;top:360px;width:930px;height:175px;font-size:54px;padding:0 50px">{c["pill"]}</div>
<div class="panel" id="pa" style="left:60px;top:590px;width:460px;height:590px">
 <div class="ic">{ICON["building"]}</div><div class="lab" style="top:190px">{c["l_label"]}</div><div class="sub" style="top:244px">{c["l_sub"]}</div>
{old_html}
 <div class="pill" id="pp1" style="left:35px;top:482px;width:390px;height:92px;font-size:{c.get("vfs",72)}px;font-weight:900;border-radius:44px">{c["l_new"]}</div></div>
<div class="panel" id="pb" style="left:580px;top:590px;width:460px;height:590px">
 <div class="ic">{ICON["buildings"]}</div><div class="lab" style="top:190px">{c["r_label"]}</div><div class="sub" style="top:244px">{c["r_sub"]}</div>
 <div class="pill" id="pp2" style="left:35px;top:482px;width:390px;height:92px;font-size:{c.get("vfs",72)}px;font-weight:900;border-radius:44px">{c["r_val"]}</div></div>
<div class="vs" id="vs" style="left:485px;top:800px">VS</div>'''
    j='''
tl.fromTo("#bd",{scale:.3,opacity:0,rotate:-12},{scale:1,opacity:1,rotate:0,duration:.5,ease:"back.out(2)"},.35);
tl.fromTo("#dv",{scaleY:0,opacity:0},{scaleY:1,opacity:1,duration:.3,ease:"power2.out"},.55);
["#t1","#t2","#t3"].forEach((s,i)=>tl.fromTo(s,{opacity:0,x:-50,filter:"blur(10px)"},{opacity:1,x:0,filter:"blur(0px)",duration:.35,ease:"power4.out"},.65+i*.12));
tl.fromTo("#pl",{opacity:0,scaleX:.6,y:20},{opacity:1,scaleX:1,y:0,duration:.45,ease:"back.out(1.6)"},1.1);
tl.fromTo("#pa",{opacity:0,x:-80},{opacity:1,x:0,duration:.45,ease:"power3.out"},1.5);
tl.fromTo("#pb",{opacity:0,x:80},{opacity:1,x:0,duration:.45,ease:"power3.out"},1.5);
tl.fromTo("#vs",{scale:0,rotate:-90},{scale:1,rotate:0,duration:.45,ease:"back.out(2.4)"},1.85);
if(document.querySelector("#oldt")){tl.fromTo("#oldt",{backgroundSize:"0% 9px"},{backgroundSize:"100% 9px",duration:.35,ease:"power2.out"},2.5);
tl.fromTo("#old",{opacity:1},{opacity:.55,duration:.3},2.6);
tl.fromTo("#ar",{opacity:0,y:-24},{opacity:1,y:0,duration:.3,ease:"bounce.out"},2.85);}
tl.fromTo("#pp1",{opacity:0,scale:.5},{opacity:1,scale:1,duration:.4,ease:"back.out(2.2)"},3.1);
tl.fromTo("#pp2",{opacity:0,scale:.5},{opacity:1,scale:1,duration:.4,ease:"back.out(2.2)"},3.3);
'''
    return h,j
def steps(c):
    rows="".join(f'<div class="row" id="r{i}" style="top:{350+i*190}px;height:150px"><div class="ri">{ICON[ic]}</div><div class="rd"></div><div class="rt" style="font-size:{c.get("rfs",50)}px">{tx}</div></div>' for i,(ic,tx) in enumerate(c["rows"]))
    h=f'''<div class="badge" id="bd" style="left:100px;top:110px;width:170px;height:170px"><div style="width:100%;height:100%;padding:18px">{ICON[c["icon"]]}</div></div>
<div class="abs" id="dv" style="left:300px;top:116px;width:5px;height:160px;background:#fff;opacity:.7"></div>
<div class="t white" id="t1" style="left:335px;top:112px;font-size:{c.get("tfs",84)}px">{c["t1"]}</div>
<div class="t white" id="t2" style="left:335px;top:200px;font-size:{c.get("tfs",84)}px">{c["t2"]}</div>
{rows}
<div class="pill" id="pl" style="left:80px;top:{350+len(c['rows'])*190+10}px;width:960px;height:140px;font-size:58px;font-weight:900">{c["pill"]}</div>'''
    j='''
tl.fromTo("#bd",{scale:.3,opacity:0,rotate:-12},{scale:1,opacity:1,rotate:0,duration:.5,ease:"back.out(2)"},.35);
tl.fromTo("#dv",{scaleY:0,opacity:0},{scaleY:1,opacity:.7,duration:.3},.55);
["#t1","#t2"].forEach((s,i)=>tl.fromTo(s,{opacity:0,x:-50,filter:"blur(10px)"},{opacity:1,x:0,filter:"blur(0px)",duration:.35,ease:"power4.out"},.65+i*.12));
document.querySelectorAll(".row").forEach((r,i)=>tl.fromTo(r,{opacity:0,x:-120},{opacity:1,x:0,duration:.45,ease:"power3.out"},1.1+i*.45));
tl.fromTo("#pl",{opacity:0,scale:.6},{opacity:1,scale:1,duration:.45,ease:"back.out(2)"},2.7);
'''
    return h,j
def stats(c):
    tiles="".join(f'<div class="tile" id="ti{i}" style="left:{i*322}px"><div class="ti">{ICON[ic]}</div><div class="tt">{tx}</div></div>' for i,(ic,tx) in enumerate(c["tiles"]))
    sts="".join(f'<div class="st" id="s{i}" style="left:{i*33.3}%"><div class="si">{ICON[ic]}</div><div class="sv">{v}</div><div class="sl">{l}</div></div>' for i,(ic,v,l) in enumerate(c["stats"]))
    h=f'''<div class="badge" id="bd" style="left:90px;top:110px;width:190px;height:190px"><div style="width:100%;height:100%;padding:22px">{ICON[c["icon"]]}</div></div>
<div class="t white" id="t1" style="left:310px;top:104px;font-size:84px">{c["t1"]}</div>
<div class="pill" id="pl" style="left:310px;top:200px;width:700px;height:112px;font-size:80px;font-weight:900;font-style:italic;border-radius:20px">{c["t2"]}</div>
<div class="t white" id="sb" style="left:0;width:100%;text-align:center;top:360px;font-size:46px;font-weight:700;line-height:1.2;white-space:normal">{c["sub"]}</div>
<div class="abs" id="tiles" style="left:90px;top:570px;width:940px;height:250px">{tiles}</div>
<div class="strip" id="strip" style="left:80px;top:900px;width:960px;height:270px">{sts}</div>'''
    j='''
tl.fromTo("#bd",{scale:.3,opacity:0,rotate:-12},{scale:1,opacity:1,rotate:0,duration:.5,ease:"back.out(2)"},.35);
tl.fromTo("#t1",{opacity:0,x:-50,filter:"blur(10px)"},{opacity:1,x:0,filter:"blur(0px)",duration:.35,ease:"power4.out"},.65);
tl.fromTo("#pl",{opacity:0,x:60,rotate:2},{opacity:1,x:0,rotate:0,duration:.4,ease:"power4.out"},.8);
tl.fromTo("#sb",{opacity:0,y:20},{opacity:1,y:0,duration:.4,ease:"power2.out"},1.2);
[0,1,2].forEach(i=>tl.fromTo("#ti"+i,{opacity:0,scale:.6,y:40},{opacity:1,scale:1,y:0,duration:.45,ease:"back.out(2)"},1.7+i*.35));
tl.fromTo("#strip",{opacity:0,y:50},{opacity:1,y:0,duration:.45,ease:"power3.out"},3.0);
[0,1,2].forEach(i=>tl.fromTo("#s"+i+" .sv",{opacity:0,scale:.5},{opacity:1,scale:1,duration:.35,ease:"back.out(2.4)"},3.3+i*.2));
'''
    return h,j

def focus(c):
    chips="".join(f'<div class="pill" id="ch{i}" style="left:{70+i*490}px;top:960px;width:460px;height:100px;font-size:38px;font-weight:800;background:rgba(10,70,34,.85);color:#fff;border:3px solid rgba(57,255,60,.7);box-shadow:none">{tx[1]}</div>' for i,tx in enumerate(c["chips"]))
    h=f'''<div class="badge" id="bd" style="left:90px;top:110px;width:190px;height:190px"><div style="width:100%;height:100%;padding:22px">{ICON[c["icon"]]}</div></div>
<div class="t white" id="t1" style="left:310px;top:104px;font-size:{c.get("tfs",78)}px">{c["t1"]}</div>
<div class="pill" id="pl" style="left:310px;top:200px;width:{c.get("pw",700)}px;height:112px;font-size:{c.get("pfs",80)}px;font-weight:900;font-style:italic;border-radius:20px">{c["t2"]}</div>
<div class="t white" id="sb" style="left:0;width:100%;text-align:center;top:360px;font-size:44px;font-weight:700;line-height:1.2;white-space:normal">{c["sub"]}</div>
<div class="panel" id="pa" style="left:80px;top:520px;width:940px;height:400px">
 <div class="lab" style="top:50px;font-size:46px">{c["p_label"]}</div>
 <div class="big lime" id="bg" style="top:120px;font-size:{c.get("bfs",190)}px;line-height:1.05;text-shadow:0 0 40px rgba(182,255,46,.6)">{c["p_big"]}</div>
 <div class="sub" style="top:340px;font-size:38px">{c["p_sub"]}</div></div>
{chips}'''
    j='''
tl.fromTo("#bd",{scale:.3,opacity:0,rotate:-12},{scale:1,opacity:1,rotate:0,duration:.5,ease:"back.out(2)"},.35);
tl.fromTo("#t1",{opacity:0,x:-50,filter:"blur(10px)"},{opacity:1,x:0,filter:"blur(0px)",duration:.35,ease:"power4.out"},.65);
tl.fromTo("#pl",{opacity:0,x:60,rotate:2},{opacity:1,x:0,rotate:0,duration:.4,ease:"power4.out"},.8);
tl.fromTo("#sb",{opacity:0,y:20},{opacity:1,y:0,duration:.4,ease:"power2.out"},1.2);
tl.fromTo("#pa",{opacity:0,scale:.8,y:40},{opacity:1,scale:1,y:0,duration:.5,ease:"back.out(1.8)"},1.6);
tl.fromTo("#bg",{opacity:0,scale:1.45,filter:"blur(14px)"},{opacity:1,scale:1,filter:"blur(0px)",duration:.3,ease:"power4.out"},2.1);
document.querySelectorAll(".pill[id^=ch]").forEach((r,i)=>tl.fromTo(r,{opacity:0,y:30,scale:.7},{opacity:1,y:0,scale:1,duration:.4,ease:"back.out(2)"},2.6+i*.25));
'''
    return h,j
def chart(c):
    h=f'''<div class="badge" id="bd" style="left:90px;top:110px;width:190px;height:190px"><div style="width:100%;height:100%;padding:22px">{ICON[c["icon"]]}</div></div>
<div class="t white" id="t1" style="left:310px;top:104px;font-size:84px">{c["t1"]}</div>
<div class="pill" id="pl" style="left:310px;top:200px;width:{c.get("pw",640)}px;height:112px;font-size:70px;font-weight:900;font-style:italic;border-radius:20px">{c["t2"]}</div>
<div class="panel" id="pa" style="left:80px;top:380px;width:940px;height:560px">
<svg viewBox="0 0 900 520" style="position:absolute;left:20px;top:20px;width:900px;height:520px">
<path d="M40 40V460H880" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="4" stroke-linecap="round"/>
<path id="cz" d="M620 150 L700 150 L700 400 L620 400Z" fill="rgba(255,59,48,.18)"/>
<path id="cl" d="M50 170 L300 140 L620 150 L700 400 L880 420" fill="none" stroke="#B6FF2E" stroke-width="16" stroke-linecap="round" stroke-linejoin="round" style="filter:drop-shadow(0 0 14px #B6FF2E)"/>
<circle id="cd" cx="700" cy="400" r="18" fill="#FF3B30"/></svg>
<div class="t lime" id="l1" style="left:70px;top:40px;font-size:44px;font-weight:800">{c["l1"]}</div>
<div class="t" id="l2" style="left:640px;top:440px;font-size:44px;font-weight:800;color:#FF6B5E">{c["l2"]}</div></div>
<div class="pill" id="pp" style="left:80px;top:1000px;width:940px;height:130px;font-size:56px;font-weight:900">{c["pill"]}</div>'''
    j='''
tl.fromTo("#bd",{scale:.3,opacity:0,rotate:-12},{scale:1,opacity:1,rotate:0,duration:.5,ease:"back.out(2)"},.35);
tl.fromTo("#t1",{opacity:0,x:-50,filter:"blur(10px)"},{opacity:1,x:0,filter:"blur(0px)",duration:.35,ease:"power4.out"},.65);
tl.fromTo("#pl",{opacity:0,x:60},{opacity:1,x:0,duration:.4,ease:"power4.out"},.8);
tl.fromTo("#pa",{opacity:0,y:50},{opacity:1,y:0,duration:.5,ease:"power3.out"},1.2);
const L=document.querySelector("#cl").getTotalLength();
tl.fromTo("#cl",{strokeDasharray:L,strokeDashoffset:L},{strokeDashoffset:0,duration:1.8,ease:"power1.inOut"},1.6);
tl.fromTo("#l1",{opacity:0,x:-30},{opacity:1,x:0,duration:.4},1.7);
tl.fromTo("#cz",{opacity:0},{opacity:1,duration:.3},2.9);
tl.fromTo("#cd",{scale:0,transformOrigin:"center"},{scale:1,duration:.3,ease:"back.out(3)"},3.2);
tl.fromTo("#l2",{opacity:0,y:-20},{opacity:1,y:0,duration:.4},3.3);
tl.fromTo("#pp",{opacity:0,scale:.6},{opacity:1,scale:1,duration:.45,ease:"back.out(2)"},3.6);
'''
    return h,j

CARDS={
 "card_vs_comps":("vs",dict(num="3",t1="COMPARE",t2="RECENT SALES",t3="(COMPS)",pill="$800K &rarr; $650K Isn&rsquo;t A Deal<br>If Comps Are $600K",l_label="List Price",l_sub="(Same Unit)",l_old="$800K",l_new="$650K",r_label="Comps",r_sub="(Similar Units)",r_val="$600K")),
 "card_steps_questions":("steps",dict(icon="clipboard",t1="3 QUESTIONS +",t2="3 REAL CONDOS",rows=[("question","1. Why Empty?"),("coins","2. Cost to Owners?"),("chart","3. Buyer Leverage?")],pill="3 REAL CONDOS")),
 "card_stats_hold_rent":("stats",dict(icon="refresh",t1="HOLD, RENT, OR",t2="DROP PRICE?",sub="Meter Keeps Running &mdash;<br>Vacancy Count &ne; Market Collapse",tiles=[("house","HOLD"),("key","RENT"),("down","DROP<br>PRICE")],stats=[("trend","-3.5%","Sales (YoY)"),("tag","97%","of Asking Price"),("calendar","39","Days on Market")])),
}
VIDEO={
 "v_apy":("focus",dict(icon="chart",t1="HIGHEST APY",t2="FINE PRINT",pw=560,sub="The highest APY is usually hiding some fine print",p_label="THE CATCH",p_big="READ IT",p_sub="before you pick the highest number",chips=[("clipboard","Check the rules"),("question","Who qualifies?")]),2.7,1.9),
 "v_varo":("focus",dict(icon="tag",t1="VARO ADVERTISES",t2="5% APY",pw=420,tfs=66,sub="But only on your first $5,000",p_label="ONLY ON YOUR FIRST",p_big="$5,000",p_sub="Varo advertised rate",chips=[("coins","$1,000+ deposits"),("chart","Positive balance")]),2.5,2.0),
 "v_drop":("vs",dict(num="5K",numfs=96,t1="ABOVE $5K",t2="RATE DROPS",t3="(Varo)",pill="Anything above 5K drops<br>to a lower rate",l_label="First $5,000",l_sub="(Varo)",l_old=None,l_new="5% APY",r_label="Above $5K",r_sub="(Varo)",r_val="Lower rate",vfs=54),4.1,1.3),
 "v_qualify":("steps",dict(icon="key",t1="TO GET THE",t2="5% APY",rows=[("coins","$1,000+ in direct deposits"),("chart","Keep a positive balance"),("tag","On your first $5,000 only")],rfs=44,pill="Varo&rsquo;s fine print"),4.5,1.0),
 "v_cliff":("chart",dict(icon="trend",t1="CIT",t2="STRONG RATE",pw=560,l1="Strong rate",l2="Cliff",pill="&hellip;then it falls off a cliff"),4.9,1.0),
 "v_cta":("steps",dict(icon="clipboard",t1="17 OPTIONS",t2="FULL BREAKDOWN",tfs=68,rows=[("chart","17 possible options"),("clipboard","Their requirements")],rfs=46,pill="Full video on YouTube"),2.75,1.6),
}
BUILD={"vs":vs,"steps":steps,"stats":stats,"focus":focus,"chart":chart}
out=pathlib.Path(sys.argv[1])
ALL={k:(v[0],v[1],5.5,1.0) for k,v in CARDS.items()}; ALL.update({k:v for k,v in VIDEO.items()})
only=sys.argv[2:]
for name,(kind,c,DUR,K) in ALL.items():
    if only and name not in only: continue
    h,j=BUILD[kind](c); end=round(DUR*K-.6,2)
    html=f'''<!doctype html><html><head><meta charset="UTF-8"/><script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1200" data-height="1312">
<div id="card" class="clip" data-start="0" data-duration="{DUR}" data-track-index="0">{h}</div></div>
<script>
const tl=gsap.timeline();
tl.fromTo("#card",{{scale:.82,opacity:0}},{{scale:1,opacity:1,duration:.45,ease:"back.out(1.5)"}},0);
{j}
tl.to("#card",{{scale:1.02,duration:.6,ease:"none"}},{end});
tl.timeScale({K});
const main=gsap.timeline({{paused:true}}); main.add(tl,0);
window.__timelines={{}};window.__timelines["main"]=main;main.seek(0);
</script></body></html>'''
    d=out/name; d.mkdir(parents=True,exist_ok=True); (d/"index.html").write_text(html,encoding="utf-8"); print("wrote",d)
