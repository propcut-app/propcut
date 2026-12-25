"""Four extra editing styles for build_reel.py, each cloned from a reference edit.

violetpop    glass number orbs, lavender glow words, white cards with a purple wave, quick white cuts
podcastgold  warm studio grade, gold glow quotes, cream cards, soft vignette, slow cream dip between scenes
noirdoc      near-monochrome documentary grade, plain white titles, black glass cards, slow fog fade between scenes
cyantour     cyan glow text with count-up numbers, whip-streak cuts, dark glass cards (property walkthroughs)

build_reel.py appends CSS[style] and BLOOM[style] to its stylesheet, merges GRADE[style] into the default grade (the realtor's own grade wins),
uses BL[style] = [seconds in, seconds out] for the bloom on every cut, adds html(style, dur) to the page and JS[style] to the timeline.
Placeholders @BW@ and @FLASH@ are filled in by build_reel.py."""

IDS = ("violetpop", "podcastgold", "noirdoc", "cyantour")

GRADE = {
    "violetpop": {"exposure": -0.04, "contrast": 1.06, "saturation": 1.1, "hue": 6.0},
    "podcastgold": {"exposure": -0.06, "contrast": 1.06, "saturation": 0.96, "hue": 3.0},
    "noirdoc": {"exposure": -0.1, "contrast": 1.12, "saturation": 0.82, "hue": 0.0},
    "cyantour": {"exposure": -0.06, "contrast": 1.08, "saturation": 1.06, "hue": -8.0},
}

BL = {"violetpop": [0.08, 0.26], "podcastgold": [0.06, 0.2], "noirdoc": [0.28, 0.7], "cyantour": [0.1, 0.3]}

BLOOM = {
    "violetpop": "\n#bloom{background:radial-gradient(circle at 50% 42%,#fff 0%,#efe6ff 50%,rgba(168,130,255,.9) 100%)}\n",
    "podcastgold": "\n#bloom{background:radial-gradient(circle at 50% 42%,#fff7e0 0%,#ffe2a0 55%,rgba(255,190,70,.8) 100%)}\n",
    "noirdoc": "\n#bloom{background:radial-gradient(ellipse at 50% 60%,#fff 0%,#e8e8e8 60%,rgba(205,205,205,.9) 100%)}\n",
    "cyantour": "\n#bloom{background:radial-gradient(circle at 50% 42%,#fff 0%,#c9f6ff 45%,rgba(0,200,255,.85) 100%)}\n",
}

CSS = {
    "violetpop": r"""
.gfx{background:#fff;color:#2b1670}
.gfx:after{content:'';position:absolute;left:-10%;right:-10%;bottom:-6%;height:34%;background:linear-gradient(180deg,#6a3dff,#3b1bb3);border-radius:55% 45% 0 0/100% 100% 0 0}
.blob{background:#e4d9ff;opacity:.7}.b2{background:#cdb9ff}
.gcard{border:0;background:rgba(255,255,255,.72);box-shadow:0 24px 70px rgba(80,50,200,.2);border-radius:44px;position:relative;z-index:1}
.gl{color:#6a3dff}.gv{color:transparent;-webkit-text-stroke:5px #6a3dff;text-shadow:none}.gs{color:#3d2a8a}.gr{color:#2b1670}.gr i{background:#6a3dff;box-shadow:none}.gvs{color:#6a3dff}.gq{color:#2b1670}
.cA,.cB{color:#efe6ff;text-shadow:0 0 30px #9b6bff,0 0 8px #b99aff}
.hero.front{width:max-content!important;max-width:1000px;left:540px!important;translate:-50% 0;padding:.04em .3em .1em!important;border-radius:.28em;color:#fff;font-weight:800;text-shadow:none;background:linear-gradient(180deg,#a37cff,#6a3dff);box-shadow:0 0 44px rgba(150,110,255,.75),0 8px 24px rgba(40,10,120,.45)}
.small{color:#fff;font-weight:300;font-style:normal;font-size:44px;letter-spacing:.02em;text-transform:lowercase;text-shadow:0 2px 12px rgba(30,10,90,.8)}
#vglow{position:absolute;inset:0;z-index:1;pointer-events:none;mix-blend-mode:screen;background:radial-gradient(ellipse at 15% 0%,rgba(140,90,255,.55),rgba(0,0,0,0) 55%),radial-gradient(ellipse at 100% 60%,rgba(110,60,255,.3),rgba(0,0,0,0) 50%)}
.bcap{background:#6a3dff;color:#fff;box-shadow:0 10px 34px rgba(90,50,255,.5)}
.orb{position:absolute;width:140px;height:140px;margin-left:-70px;border-radius:50%;z-index:14;opacity:0;background:radial-gradient(circle at 32% 28%,rgba(255,255,255,.7),rgba(180,150,255,.28) 55%,rgba(60,20,160,.55));border:3px solid rgba(255,255,255,.55);box-shadow:0 14px 40px rgba(60,20,160,.5),inset 0 0 30px rgba(255,255,255,.25);color:#fff;font-family:var(--fd);font-weight:@BW@;font-size:78px;display:flex;align-items:center;justify-content:center;text-shadow:0 0 16px rgba(180,150,255,.9)}
""",
    "podcastgold": r"""
.gfx{background:linear-gradient(180deg,#f1e8da,#e6d8c4);color:#2a2014}
.blob{background:#fff7e6;opacity:.55}.b2{background:#d9b98a;opacity:.35}
.gcard{border:0;background:rgba(255,252,246,.82);box-shadow:0 30px 80px rgba(60,40,10,.18);border-radius:34px}
.gl{color:#8a6a3a;letter-spacing:.12em}.gv{color:#2a2014;text-shadow:none}.gs{color:#4a3a22}.gr{color:#2a2014}.gr i{background:#b98a3a;box-shadow:none}.gvs{color:#8a6a3a}.gq{color:#2a2014}
.cw,.cA,.cB,.hero.front{color:#fff;font-weight:600;letter-spacing:0;text-transform:none;text-shadow:0 3px 22px rgba(0,0,0,.7),0 0 3px rgba(0,0,0,.35)}
.small{font-style:italic;font-weight:400;font-size:46px;letter-spacing:0}
#root .cl{font-weight:600;letter-spacing:0;text-shadow:0 3px 18px rgba(0,0,0,.85),0 0 4px rgba(0,0,0,.55)}
.bcap{background:rgba(255,250,240,.94);color:#2a2014;font-weight:600;box-shadow:0 10px 30px rgba(0,0,0,.3)}
.pgcream{position:absolute;left:0;width:1080px;background:linear-gradient(180deg,#f2e9db,#e8dcc8)}
.pgf.mimgf{left:70px;top:480px;width:940px;height:1100px;border-radius:42px;box-shadow:0 34px 80px rgba(60,40,10,.32)}
.pgf.mimg{left:70px;top:70px;width:940px;height:800px;border-radius:42px;box-shadow:0 30px 70px rgba(60,40,10,.3)}
#vig{position:absolute;inset:0;z-index:1;pointer-events:none;background:radial-gradient(ellipse at 50% 45%,rgba(0,0,0,0) 55%,rgba(30,15,0,.5) 100%)}
""",
    "noirdoc": r"""
.gfx{background:radial-gradient(circle at 50% 30%,#1c2523,#050606);color:#f2f2f0}
.blob{background:#555;opacity:.25}.b2{background:#2f4a44;opacity:.35}
.gcard{border:0;background:rgba(255,255,255,.06);border-top:2px solid rgba(255,255,255,.5);border-bottom:2px solid rgba(255,255,255,.5);border-radius:0;box-shadow:none}
.gl{color:#c9c9c4;letter-spacing:.3em}.gv{color:#fff;text-shadow:0 2px 24px rgba(0,0,0,.6)}.gs{color:#c9c9c4}.gr{color:#f2f2f0}.gr i{background:#fff;box-shadow:none}.gvs{color:#c9c9c4}.gq{color:#fff}
.cw,.cA,.cB,.hero.front{color:#fff;font-weight:400;letter-spacing:.24em;text-indent:.24em;text-shadow:0 2px 26px rgba(0,0,0,.85),0 0 2px rgba(0,0,0,.5)}
.small{font-weight:300;letter-spacing:.3em;font-size:34px;text-transform:uppercase;opacity:.9}
#root .cl{font-weight:500;letter-spacing:.01em;text-shadow:0 2px 14px rgba(0,0,0,.9),0 0 3px rgba(0,0,0,.6)}
.bcap{background:rgba(0,0,0,.55);color:#fff;border:1px solid rgba(255,255,255,.4);box-shadow:none;font-weight:500}
.mono{position:absolute;inset:0;background:#000;mix-blend-mode:saturation;opacity:0;z-index:4;pointer-events:none}
#vig{position:absolute;inset:0;z-index:1;pointer-events:none;background:radial-gradient(ellipse at 50% 45%,rgba(0,0,0,0) 45%,rgba(0,0,0,.75) 100%)}
""",
    "cyantour": r"""
.gfx{background:radial-gradient(circle at 30% 20%,#0d2a35,#03080b)}
.blob{background:#00c8ff;opacity:.35}.b2{background:#0090c0;opacity:.3}
.gcard{border:3px solid #43dcff;box-shadow:0 0 44px rgba(0,200,255,.5),inset 0 0 40px rgba(0,200,255,.12)}
.gl{color:#7df3ff}.gv{color:#eaffff;text-shadow:0 0 30px #00d4ff,0 0 8px #00d4ff}.gr i{background:#00d4ff;box-shadow:0 0 18px #00d4ff}.gvs{color:#7df3ff}
.cw,.cA,.cB,.hero.front{color:#a8f6ff;font-weight:800;letter-spacing:.01em;text-shadow:0 0 16px #19dcff,0 0 44px #00b8ff,0 3px 0 #0aa8c7;transform-style:preserve-3d;z-index:6}
.hero.front[data-t]::before,.hero.front[data-t]::after{content:attr(data-t);position:absolute;left:0;top:0;width:100%;text-align:center;pointer-events:none;white-space:inherit;box-sizing:border-box;padding:inherit;letter-spacing:inherit}
.hero.front[data-t]::before{color:#0b9bbd;transform:translateZ(-16px);text-shadow:0 0 22px #00b8ff}
.hero.front[data-t]::after{color:#064a60;transform:translateZ(-34px);text-shadow:0 18px 30px rgba(0,0,0,.6)}
.ctile{position:absolute;z-index:4;border-radius:34px;overflow:hidden;border:4px solid rgba(255,255,255,.92);box-shadow:0 0 30px rgba(0,200,255,.55),0 18px 40px rgba(0,0,0,.5);background:#0a2330}
.ctile img{width:100%;height:100%;object-fit:cover;display:block}
.small{color:#fff;font-weight:400;font-style:normal;font-size:48px;letter-spacing:.01em;text-shadow:0 3px 16px rgba(0,0,0,.8)}
.bcap{background:#00d4ff;color:#032028;box-shadow:0 0 30px rgba(0,212,255,.6)}
#wm{position:absolute;left:46px;top:64px;z-index:15;max-width:520px;font-family:var(--fd);font-weight:700;font-size:38px;line-height:1.02;color:#fff;letter-spacing:.01em;text-shadow:0 2px 12px rgba(0,0,0,.65)}
#wmh{position:absolute;left:46px;bottom:60px;z-index:15;font-family:var(--fb);font-weight:600;font-size:28px;letter-spacing:.04em;color:#fff;opacity:.9;text-shadow:0 2px 10px rgba(0,0,0,.7)}
#whip{position:absolute;top:0;left:-200px;width:1480px;height:1920px;z-index:27;opacity:0;pointer-events:none;mix-blend-mode:screen;background:repeating-linear-gradient(90deg,rgba(150,240,255,0) 0,rgba(150,240,255,0) 20px,rgba(150,240,255,.35) 60px,rgba(150,240,255,0) 100px);filter:blur(10px)}
""",
}

JS = {
    "violetpop": r"""  {const FL=[0].concat(@FLASH@);tl.set(".orb",{opacity:0,scale:0},0);
    FL.forEach((t,i)=>{const j=i%3;if(j===0&&i>0)tl.to(".orb",{opacity:0,scale:.6,duration:.2,ease:"power1.in",immediateRender:false},Math.max(0,t-.02));
      tl.fromTo("#orb"+j,{opacity:0,scale:0},{opacity:1,scale:1,duration:.42,ease:"back.out(2.2)",immediateRender:false},t+.15);
      if(j===2)tl.to(".orb",{opacity:0,scale:.7,duration:.35,ease:"power1.in",immediateRender:false},t+2.4)})}
""",
    "cyantour": r"""  {const FL=[0].concat(@FLASH@);tl.set("#whip",{opacity:0},0);
    FL.slice(1).forEach(t=>{tl.fromTo("#whip",{opacity:0,x:-260},{opacity:.95,x:0,duration:.1,ease:"power2.in",immediateRender:false},Math.max(0,t-.14));tl.to("#whip",{opacity:0,x:260,duration:.24,ease:"power2.out",immediateRender:false},t)});
    document.querySelectorAll(".hero.front").forEach(el=>{const tx=(el.textContent||"").trim();const m=tx.match(/^(\$?)([\d,]+)(\.\d+)?([kKmM%]?)$/);if(!m||el.children.length)return;
      const end=parseFloat(m[2].replace(/,/g,"")),st=+el.dataset.start||0,o={v:0},cm=m[2].indexOf(",")>=0;
      tl.to(o,{v:end,duration:.9,ease:"power2.out",onUpdate:()=>{const n=Math.round(o.v);el.textContent=m[1]+(cm?n.toLocaleString("en-US"):String(n))+(m[3]||"")+m[4];el.dataset.t=el.textContent}},st+.05)})}
""",
}


def html(style, dur, brand=None, chest=1260):
    if style == "violetpop":      # numbered glass orbs sit on the chest as a small pyramid (1 and 2 side by side, 3 below), like the reference
        pos = [(430, chest - 420), (650, chest - 420), (540, chest - 270)]
        _glow = '<div id="vglow" class="clip" data-start="0" data-duration="%s" data-track-index="93"></div>' % dur
        if (brand or {}).get("orbs") is False: return _glow       # the numbered orbs only make sense for numbered tips; brief.brand.orbs = false switches them off
        return _glow + "".join('<div id="orb%d" class="orb clip" data-start="0" data-duration="%s" data-track-index="%d" style="left:%dpx;top:%dpx">%d</div>' % (k, dur, 94 - k, pos[k][0], pos[k][1], k + 1) for k in range(3))
    if style in ("podcastgold", "noirdoc"):
        return '<div id="vig" class="clip" data-start="0" data-duration="%s" data-track-index="94"></div>' % dur
    if style == "cyantour":
        b = brand or {}; name = (b.get("brokerage") or b.get("agent") or "").strip(); hd = (b.get("handle") or "").strip()
        wm = ('<div id="wm" class="clip" data-start="0" data-duration="%s" data-track-index="96">%s</div>' % (dur, name.replace("&", "&amp;").replace("<", "&lt;"))) if name else ""
        wh = ('<div id="wmh" class="clip" data-start="0" data-duration="%s" data-track-index="97">%s</div>' % (dur, hd.replace("&", "&amp;").replace("<", "&lt;"))) if hd else ""
        return '<div id="whip" class="clip" data-start="0" data-duration="%s" data-track-index="94"></div>' % dur + wm + wh
    return ""


# ---------------------------------------------------------------- formats with their own world (layout + backdrop + motion)
IDS = IDS + ("trailer", "toon", "arcade", "pinkpop", "pixelband")
GRADE.update({"trailer": {"exposure": -0.08, "contrast": 1.14, "saturation": 0.78, "hue": -6.0},
              "toon": {"exposure": 0.02, "contrast": 1.04, "saturation": 1.18, "hue": 0.0},
              "arcade": {"exposure": -0.05, "contrast": 1.1, "saturation": 1.15, "hue": 10.0},
              "pinkpop": {"exposure": 0.02, "contrast": 1.06, "saturation": 1.08, "hue": 0.0},
              "pixelband": {"exposure": -0.02, "contrast": 1.08, "saturation": 1.04, "hue": 0.0}})
BL.update({"trailer": [0.3, 0.75], "toon": [0.08, 0.24], "arcade": [0.1, 0.3], "pinkpop": [0.12, 0.34], "pixelband": [0.2, 0.34]})
BLOOM.update({"trailer": "\n#bloom{background:#000}\n", "toon": "\n#bloom{background:radial-gradient(circle at 50% 40%,#fff 0%,#fff6b0 60%,rgba(255,210,60,.8) 100%)}\n",
              "arcade": "\n#bloom{background:radial-gradient(circle at 50% 42%,#fff 0%,#e1c7ff 50%,rgba(150,80,255,.9) 100%)}\n",
              "pinkpop": "\n#bloom{background:radial-gradient(circle at 50% 40%,#fff 0%,#fbd3ff 55%,rgba(238,147,246,.85) 100%)}\n",
              "pixelband": "\n#bloom{background-color:#127BDE;background-image:linear-gradient(45deg,#93BCE8 25%,transparent 25%,transparent 75%,#93BCE8 75%),linear-gradient(45deg,#93BCE8 25%,transparent 25%,transparent 75%,#93BCE8 75%),linear-gradient(90deg,#0A0AF0 0,#0A0AF0 0);background-size:120px 120px,120px 120px,100% 100%;background-position:0 0,60px 60px,0 0}\n"})

_SKY = ('<svg id="world" class="clip" data-start="0" data-duration="%s" data-track-index="90" viewBox="0 0 1080 1920" style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:0">'
        '<defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4cc2ff"/><stop offset=".6" stop-color="#bff0ff"/><stop offset="1" stop-color="#fff3c4"/></linearGradient></defs>'
        '<rect width="1080" height="1920" fill="url(#sk)"/><circle cx="900" cy="250" r="110" fill="#ffd93b"/><circle cx="900" cy="250" r="150" fill="#ffd93b" opacity=".3"/>'
        '<g fill="#fff"><ellipse cx="200" cy="420" rx="150" ry="52"/><ellipse cx="290" cy="395" rx="90" ry="60"/><ellipse cx="760" cy="640" rx="170" ry="56"/><ellipse cx="860" cy="610" rx="95" ry="62"/><ellipse cx="150" cy="900" rx="130" ry="44"/></g>'
        '<path d="M0 1560C200 1440 420 1520 620 1450S940 1420 1080 1470V1920H0Z" fill="#7fd957"/><path d="M0 1700C240 1620 480 1700 720 1640S980 1620 1080 1650V1920H0Z" fill="#52b83a"/>'
        '<g><circle cx="140" cy="1530" r="34" fill="#2e8f2a"/><rect x="132" y="1540" width="16" height="50" fill="#8a5a2b"/><circle cx="960" cy="1560" r="42" fill="#2e8f2a"/><rect x="951" y="1570" width="18" height="60" fill="#8a5a2b"/></g></svg>')
_NIGHT = ('<svg id="world" class="clip" data-start="0" data-duration="%s" data-track-index="90" viewBox="0 0 1080 1920" style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:0">'
          '<defs><linearGradient id="ng" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#120a3a"/><stop offset=".7" stop-color="#4a1a8c"/><stop offset="1" stop-color="#ff4fa3"/></linearGradient></defs>'
          '<rect width="1080" height="1920" fill="url(#ng)"/><g fill="#fff">%s</g><path d="M0 1700h60v-70h60v-120h80v120h60v-60h70v130h90v-190h70v190h60v-90h80v90h90v-150h70v150h110v80H0Z" fill="#1a0c45"/></svg>')
_STARS = "".join('<rect x="%d" y="%d" width="%d" height="%d" opacity=".%d"/>' % ((i * 197) % 1060, (i * 331) % 1300, 8 if i % 3 else 14, 8 if i % 3 else 14, 4 + i % 5) for i in range(34))
_GRAIN = ('<svg id="grain" class="clip" data-start="0" data-duration="%s" data-track-index="95" style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:6;pointer-events:none;mix-blend-mode:overlay;opacity:.5">'
          '<filter id="gf"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/></filter><rect width="1080" height="1920" filter="url(#gf)"/></svg>')

CSS.update({
 "trailer": r"""
#aroll,#cut{clip-path:inset(230px 0 230px 0)}
#root,body{background:#000}
.hero.front,.hero{font-family:'Playfair Display',serif!important;font-weight:400!important;letter-spacing:.28em!important;text-transform:uppercase;color:#f3ecdd!important;text-shadow:0 0 30px rgba(0,0,0,.8)!important;font-size:min(var(--fs,84px),84px)}
.small{font-family:'Inter',sans-serif;letter-spacing:.5em;font-size:26px!important;text-transform:uppercase;color:#d9c7a0!important}
.gfx{background:#0b0b0d;color:#f3ecdd}
""",
 "toon": r"""
#aroll,#cut{left:40px!important;top:1000px!important;width:520px!important;height:880px!important;border-radius:70px;object-fit:cover;box-shadow:0 0 0 12px #fff,0 24px 0 12px rgba(0,0,0,.18)}
#root,body{background:#7fd2ff}
.hero.front,.hero{font-family:'Archivo Black',sans-serif!important;font-weight:400!important;text-transform:uppercase;color:transparent!important;background:linear-gradient(180deg,#ff3b5c 0 33%,#ffb800 33% 66%,#29c46a 66%);-webkit-background-clip:text;background-clip:text;-webkit-text-stroke:10px #fff;paint-order:stroke fill;filter:drop-shadow(0 10px 0 rgba(0,0,0,.25));text-align:center!important;letter-spacing:.02em!important}
.hero.front{left:0!important;width:1080px!important;top:480px!important;font-size:150px!important;line-height:1}
.small{top:400px!important;left:0!important;width:1080px;text-align:center}
.small{font-family:'Archivo Black',sans-serif;color:#1a6bd8!important;-webkit-text-stroke:6px #fff;paint-order:stroke fill;font-size:48px!important}
.gfx{background:#fff7d6;color:#1a2b5f}
""",
 "pinkpop": r"""
.hero.front,.hero{font-family:'Montserrat',sans-serif!important;font-weight:800!important;font-style:italic!important;text-transform:lowercase;color:#ee93f6!important;letter-spacing:-.025em!important;text-align:left!important;text-shadow:0 0 22px rgba(238,147,246,.45),0 5px 20px rgba(0,0,0,.35)!important}
.small{font-family:'Inter',sans-serif!important;font-weight:300!important;font-size:52px!important;color:#fff!important;text-transform:none;letter-spacing:-.01em;text-shadow:0 2px 14px rgba(0,0,0,.55)!important}
.bcap{background:rgba(120,70,150,.55)!important;color:#fff!important;backdrop-filter:blur(14px);border:2px solid rgba(255,255,255,.4);box-shadow:0 8px 30px rgba(60,20,90,.35)!important;font-family:'Montserrat',sans-serif!important;font-style:italic;text-transform:lowercase;letter-spacing:-.01em}
""",
 "pixelband": r"""
.hero.front,.hero{font-family:'Archivo Black','Montserrat',sans-serif!important;font-weight:900!important;text-transform:uppercase;color:#FFC93C!important;letter-spacing:-.01em!important;text-align:center!important;text-shadow:0 6px 22px rgba(0,0,0,.55)!important;line-height:.98!important}
.small{font-family:'Montserrat',sans-serif!important;font-weight:800!important;font-size:58px!important;color:#fff!important;text-transform:uppercase;letter-spacing:.01em;text-shadow:0 3px 16px rgba(0,0,0,.6)!important}
.bcap{background:rgba(255,255,255,.08)!important;color:#fff!important;backdrop-filter:blur(10px);border:3px solid #fff;border-radius:22px!important;box-shadow:0 8px 30px rgba(0,0,0,.3)!important;font-family:'Inter',sans-serif!important;font-weight:600;text-transform:none;letter-spacing:0}
.gfx .big,.gfx h1,.gfx .hd{font-family:'Archivo Black',sans-serif;text-transform:uppercase}
.gfx .blob{display:none!important}
.gfx{background:radial-gradient(130% 70% at 50% 108%,#3aa6ff 0%,#127BDE 48%,#0b57b5 100%);color:#fff;overflow:hidden}
.gfx::after{content:"";position:absolute;right:0;top:0;bottom:0;width:260px;background-image:linear-gradient(45deg,rgba(147,188,232,.55) 25%,transparent 25%,transparent 75%,rgba(147,188,232,.55) 75%),linear-gradient(45deg,rgba(147,188,232,.55) 25%,transparent 25%,transparent 75%,rgba(147,188,232,.55) 75%);background-size:70px 70px;background-position:0 0,35px 35px;-webkit-mask-image:linear-gradient(90deg,transparent,#000 85%);mask-image:linear-gradient(90deg,transparent,#000 85%);opacity:.55;pointer-events:none}
.gfx.white{background:#fff;color:#2B2FB0}.gfx.white::after{opacity:.35}
.gfx.dark{background:linear-gradient(180deg,#23262d,#0d0e11);}.gfx.dark::after{display:none}
.gfx *{box-sizing:border-box}
.gfx .gwrap{position:absolute!important;left:0;right:0;top:0;bottom:0;width:100%!important;display:flex;align-items:center;justify-content:center}
.gfx .gcard{background:none!important;border:none!important;box-shadow:none!important;backdrop-filter:none!important;padding:0 50px!important;width:100%!important;max-width:none!important;margin:0!important;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:26px;text-align:center}
.gfx .gl{font:800 44px 'Inter',sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#cfe5ff}
.gfx .gv{font-family:'Archivo Black',sans-serif;font-weight:900;color:#fff;text-shadow:0 10px 40px rgba(0,0,0,.25);white-space:normal;line-height:.94;text-transform:uppercase;text-align:center}
.gfx .gs{font:600 54px/1.2 'Inter',sans-serif;color:#e8f2ff}
.gfx.white .gv{color:#2B2FB0;text-shadow:none}.gfx.white .gl{color:#9aa0b0}.gfx.white .gs{color:#2B2FB0}
.bcap.bband{left:0!important;width:1080px!important;max-width:1080px!important;border:none!important;border-radius:0!important;background:#fff!important;color:#2B2FB0!important;font:800 72px/1.1 'Inter',sans-serif!important;font-style:normal!important;text-transform:none!important;padding:56px 64px!important;text-align:left;white-space:normal!important;box-shadow:0 0 0 3000px rgba(14,16,22,.62)!important;backdrop-filter:none!important}
.gpill{width:880px;max-width:100%;border:5px solid #fff;border-radius:46px;padding:34px 44px;font:700 66px/1.1 'Inter',sans-serif;color:#fff;text-align:center;background:rgba(255,255,255,.07);box-shadow:0 0 50px rgba(255,255,255,.22),inset 0 0 30px rgba(255,255,255,.06)}
.gfx.white .gpill{border-color:#2B2FB0;color:#2B2FB0;background:none;box-shadow:none}
.gband{width:1080px;margin:0 -50px;background:#fff;color:#2B2FB0;font:800 78px/1.1 'Inter',sans-serif;padding:60px 70px;text-align:left;box-shadow:0 0 80px rgba(0,0,0,.5)}
.gtag{margin-top:20px;font:900 54px 'Archivo Black',sans-serif;color:#FFC93C;letter-spacing:.1em}
.glap{width:940px;margin:0 auto;perspective:1600px}.glap .gscr{height:660px;background:#f4f6fa;border:18px solid #23262b;border-bottom-width:26px;border-radius:30px 30px 8px 8px;transform:rotateX(8deg) rotateY(-14deg);transform-origin:50% 100%;padding:34px 42px;box-shadow:0 50px 90px rgba(0,0,0,.5);color:#222;text-align:left}
.glap .gbase{height:38px;width:1060px;margin:0 -60px;background:linear-gradient(#d8dce3,#8f95a1);border-radius:0 0 46px 46px;transform:rotateX(8deg) rotateY(-14deg);box-shadow:0 30px 60px rgba(0,0,0,.4)}
.gnav{display:flex;gap:34px;align-items:center;font:500 32px 'Inter',sans-serif;color:#667}.gnav b{margin-right:auto;font:800 40px 'Inter',sans-serif;color:#127BDE}
.gsb{margin:40px 0 18px;border:4px solid #127BDE;border-radius:48px;padding:22px 34px;font:600 44px 'Inter',sans-serif;color:#111;background:#fff;display:flex;align-items:center}.gsb u{width:4px;height:50px;background:#127BDE;margin-left:8px}
.gsug{padding:20px 34px;font:500 38px 'Inter',sans-serif;color:#444;border-bottom:2px solid #e3e6ec;background:#fff}
""",
 "arcade": r"""
#aroll,#cut{clip-path:inset(170px 40px 330px 40px round 18px)}
#root,body{background:#120a3a}
.hero.front,.hero{font-family:'Courier New',monospace!important;font-weight:900!important;text-transform:uppercase;color:#ffd23b!important;letter-spacing:.06em!important;text-shadow:6px 6px 0 #c2410c,12px 12px 0 #3b0764!important}
.small{font-family:'Courier New',monospace;font-weight:900;color:#5ff2ff!important;letter-spacing:.2em;text-transform:uppercase;text-shadow:3px 3px 0 #3b0764}
.gfx{background:#1b0f55;color:#ffd23b}
""",
})
SCENERY = ""
_html_old = html
def html(style, dur, brand=None, chest=1260):
    if style == "pixelband": return '<div id="pbgrad" class="clip" data-start="0" data-duration="%s" data-track-index="92" style="position:absolute;left:0;right:0;bottom:0;height:560px;z-index:2;pointer-events:none;background:linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,.62))"></div>' % dur
    if style == "trailer": return '<div id="vig" class="clip" data-start="0" data-duration="%s" data-track-index="94"></div>' % dur + _GRAIN % dur
    if style in ("toon", "arcade", "trailer") and SCENERY:
        return ('<svg id="world" class="clip" data-start="0" data-duration="%s" data-track-index="90" viewBox="0 0 1080 1920" style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:0">%s</svg>' % (dur, SCENERY)) + (_html_old(style, dur, brand, chest) if style == "trailer" else "") + (_GRAIN % dur if style == "trailer" else "")
    if style == "toon": return _SKY % dur
    if style == "arcade": return (_NIGHT % (dur, _STARS)) + '<div id="scan" class="clip" data-start="0" data-duration="%s" data-track-index="95" style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:6;pointer-events:none;background:repeating-linear-gradient(0deg,rgba(0,0,0,.18) 0 3px,transparent 3px 6px)"></div>' % dur
    return _html_old(style, dur, brand, chest)


# ---------------------------------------------------------------- "Behind the Person": the key word sits BEHIND the speaker all through the video
# id -> (name, one-line look, case, css for the behind word, css for the front subtitles)
_P, _A, _I, _O, _G, _M = "'Playfair Display',serif", "'Archivo Black',sans-serif", "'Inter',sans-serif", "'Oswald',sans-serif", "'EB Garamond',serif", "'Montserrat',sans-serif"
_MONO = "'Courier New',monospace"
BP = {
 "bp_sprayline": ("Sprayline", "Red spray-painted phrase behind, clean serif captions", "lower", f"font-family:{_A};color:#e5252a;text-shadow:0 0 14px #e5252a,3px 3px 0 #7a0f12;letter-spacing:.01em", f"font-family:{_P};color:#fff"),
 "bp_goldenhour": ("Golden Hour", "Large pale-yellow editorial words behind", "lower", f"font-family:{_G};font-weight:500;color:#f4e7a1;letter-spacing:-.01em", f"font-family:{_G};color:#f4e7a1;font-style:italic"),
 "bp_ghostline": ("Ghostline", "Dense white headline cutting behind the subject", "upper", f"font-family:{_O};font-weight:700;color:#fff;letter-spacing:-.01em;line-height:.9", f"font-family:{_I};color:#fff;font-weight:600"),
 "bp_limeswipe": ("Lime Swipe", "Black italic phrase on a sharp lime plate", "upper", f"font-family:{_A};font-style:italic;color:#0a0a0a;background:#c8ff1f;padding:.04em .22em;transform:skewX(-8deg)", f"font-family:{_I};color:#fff"),
 "bp_monument": ("Monument", "Lime uppercase hit behind, handwritten subtitle", "upper", f"font-family:{_O};font-weight:700;color:#b8ff2a;letter-spacing:.01em", f"font-family:{_P};font-style:italic;color:#fff"),
 "bp_sunburst": ("Sunburst", "Bright yellow headline bouncing behind", "upper", f"font-family:{_A};color:#ffd400;text-shadow:0 6px 0 #b88a00", f"font-family:{_G};color:#fff"),
 "bp_crimson": ("Crimson", "Red editorial phrase behind soft-white subtitle", "lower", f"font-family:{_P};font-weight:700;color:#d4202a", f"font-family:{_P};color:#fff4ee"),
 "bp_gatekeep": ("Gatekeep", "Royal-blue brush-script word behind", "lower", f"font-family:{_P};font-style:italic;font-weight:700;color:#2a4bdf;transform:rotate(-6deg)", f"font-family:{_I};color:#fff;font-weight:700"),
 "bp_retrocut": ("Retro Cut", "8-bit pixel word behind, typewriter subtitles", "upper", f"font-family:{_MONO};font-weight:900;color:#ff4fb8;text-shadow:5px 0 0 #7a2bff,0 5px 0 #7a2bff,5px 5px 0 #3b0764;letter-spacing:.04em", f"font-family:{_MONO};color:#fff"),
 "bp_sticker": ("Sticker", "Chunky comic word behind, cream subtitles", "upper", f"font-family:{_A};color:#fff3d6;-webkit-text-stroke:8px #1a1a1a;paint-order:stroke fill;text-shadow:0 10px 0 #1a1a1a", f"font-family:{_A};color:#fff3d6"),
 "bp_calligraph": ("Calligraph", "Ornate cobalt calligraphy word behind", "lower", f"font-family:{_P};font-style:italic;font-weight:500;color:#1f4fd6", f"font-family:{_P};color:#f7f4ee"),
 "bp_soundwave": ("Soundwave", "Fat rounded olive word behind", "lower", f"font-family:{_A};color:#76852a;letter-spacing:-.02em", f"font-family:{_I};color:#fffaf0;font-weight:600"),
 "bp_signal": ("Signal", "Neon-green impact word behind", "upper", f"font-family:{_O};font-weight:700;color:#39ff14;text-shadow:0 0 26px #39ff14", f"font-family:{_I};color:#fff"),
 "bp_kumar": ("Kumar", "Big red editorial serif locked behind", "upper", f"font-family:{_P};font-weight:900;color:#c8102e", f"font-family:{_I};color:#fff;font-weight:600"),
 "bp_deepfocus": ("Deep Focus", "Text in real 3D space behind you", "upper", f"font-family:{_M};font-weight:800;color:#f2f2f2;transform:perspective(900px) rotateX(18deg) rotateY(-14deg);text-shadow:0 30px 40px rgba(0,0,0,.5)", f"font-family:{_I};color:#fff"),
 "bp_eclipse": ("Eclipse", "Key word locks behind, subtitles ride the chest", "upper", f"font-family:{_M};font-weight:800;color:#fff;letter-spacing:.02em", f"font-family:{_M};color:#fff;font-weight:600"),
 "bp_tallbevel": ("Tall Bevel", "Giant lit stretched word behind the head", "upper", f"font-family:{_O};font-weight:700;color:#ffe9a8;transform:scaleY(1.5);transform-origin:50% 100%;background:linear-gradient(180deg,#fff7d0,#e9a93a 55%,#8a5a12);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent", f"font-family:{_I};color:#fff"),
 "bp_tailored": ("Tailored Type", "Magazine type pairing context, script and condensed", "upper", f"font-family:{_O};font-weight:700;color:#f6efe6", f"font-family:{_P};font-style:italic;color:#f6efe6"),
 "bp_purplestack": ("Purple Stack", "Mixed-font lavender headlines behind", "upper", f"font-family:{_O};font-weight:700;color:#c9b3ff;text-shadow:0 0 18px rgba(150,100,255,.6)", f"font-family:{_I};color:#fff"),
 "bp_limedepth": ("Lime Depth", "White setup line in front, lime payoff behind", "upper", f"font-family:{_O};font-weight:700;color:#b6ff2a", f"font-family:{_I};color:#fff;font-weight:700"),
 "bp_pastelfisheye": ("Pastel Fisheye", "Pastel editorial type bending around you", "lower", f"font-family:{_P};font-style:italic;color:#ffc7dc;transform:perspective(700px) rotateX(10deg) scale(1.08);text-shadow:0 0 22px rgba(255,170,210,.6)", f"font-family:{_P};color:#fff"),
}
IDS = IDS + tuple(BP)
for _k, (_n, _d, _c, _h, _s) in BP.items():
    GRADE[_k] = {"exposure": -0.03, "contrast": 1.08, "saturation": 1.04, "hue": 0.0}
    BL[_k] = [0.08, 0.26]
    BLOOM[_k] = "\n#bloom{background:radial-gradient(circle at 50% 42%,#fff 0%,#eee 60%,rgba(200,200,200,.9) 100%)}\n"
    CSS[_k] = ".hero{%s;font-weight:inherit;text-transform:none!important;text-shadow:inherit}\n.hero:not(.front){%s;z-index:2;white-space:nowrap!important;padding:0!important;left:0!important;width:1080px!important;text-align:center!important}\n.hero.front{%s}\n.cl{%s;text-shadow:0 3px 14px rgba(0,0,0,.6)}\n.gfx{background:#111;color:#fff}\n" % ("", _h, _s, _s)
BP_CASE = {k: v[2] for k, v in BP.items()}


# ---------------------------------------------------------------- Lemo-Opuscar styles (grammar taken from the Lemo-Opuscar library: palette, type, caption component, transitions)
# id -> (name, one-line look, accent)
LEMO = {
 "lemo_keynote": ("Dark Keynote", "Near-black stage, one lime accent, UI-toast captions, expand/collapse cuts", "#B7F34A"),
 "lemo_swiss": ("Swiss Motion", "Off-white grid cards, one signal red, flush-left lowercase, knife wipes", "#E30613"),
 "lemo_deco": ("Art Deco", "Black lacquer and engraved gold, centred axis, doors that split on every cut", "#D9B25F"),
 "lemo_pop": ("Pop Art", "Red, yellow and blue plates, outlined condensed type, paper-slip captions", "#FFD21F"),
 "lemo_riso": ("Risograph", "Warm paper, blue and pink soy inks, overprint circles between scenes", "#FF48B0"),
}
IDS = IDS + tuple(LEMO)
GRADE.update({"lemo_keynote": {"exposure": -0.06, "contrast": 1.1, "saturation": 0.94, "hue": 0.0},
              "lemo_swiss": {"exposure": 0.0, "contrast": 1.06, "saturation": 0.9, "hue": 0.0},
              "lemo_deco": {"exposure": -0.07, "contrast": 1.12, "saturation": 0.88, "hue": 4.0},
              "lemo_pop": {"exposure": 0.02, "contrast": 1.12, "saturation": 1.12, "hue": 0.0},
              "lemo_riso": {"exposure": 0.02, "contrast": 1.04, "saturation": 0.96, "hue": 0.0}})
BL.update({"lemo_keynote": [0.14, 0.3], "lemo_swiss": [0.2, 0.3], "lemo_deco": [0.2, 0.3], "lemo_pop": [0.2, 0.3], "lemo_riso": [0.2, 0.3]})
BLOOM.update({"lemo_keynote": "\n#bloom{background:radial-gradient(120% 80% at 50% 0%,#1b1e27 0%,#07080b 70%)}\n",
              "lemo_swiss": "\n#bloom{background:#EAE9E5;background-image:linear-gradient(#111 0 0);background-size:100% 14px;background-repeat:no-repeat;background-position:0 0}\n",
              "lemo_deco": "\n#bloom{background:repeating-conic-gradient(from 0deg at 50% 100%,#17120a 0 6deg,#0b0804 6deg 12deg)}\n",
              "lemo_pop": "\n#bloom{background-color:#E4232B;background-image:radial-gradient(#FFD21F 26%,transparent 28%);background-size:44px 44px}\n",
              "lemo_riso": "\n#bloom{background-color:#0078BF}\n"})


def _lemo_css(bg, ink, acc, lab, hfont, bfont, sub, extra=""):
    """cards shared by every Lemo style: bg = card background, ink = text, acc = accent, lab = label colour"""
    return (f".gfx{{background:{bg};color:{ink};overflow:hidden}}.gfx .blob{{display:none!important}}.gfx *{{box-sizing:border-box}}\n"
            ".gfx .gwrap{position:absolute!important;left:0;right:0;top:0;bottom:0;width:100%!important;display:flex;align-items:center;justify-content:center}\n"
            ".gfx .gcard{background:none!important;border:none!important;box-shadow:none!important;backdrop-filter:none!important;padding:0 60px!important;width:100%!important;max-width:none!important;margin:0!important;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:26px;text-align:center}\n"
            f".gfx .gl{{font:700 40px {bfont};letter-spacing:.16em;text-transform:uppercase;color:{lab}}}\n"
            f".gfx .gv{{font-family:{hfont};font-weight:900;color:{acc};white-space:normal;line-height:.94;text-align:center;{sub}}}\n"
            f".gfx .gs{{font:600 54px/1.2 {bfont};color:{ink}}}\n"
            f".gpill{{width:880px;max-width:100%;border:5px solid {ink};border-radius:46px;padding:34px 44px;font:700 62px/1.1 {bfont};color:{ink};text-align:center}}\n"
            f".gband{{width:1080px;margin:0 -60px;background:{ink};color:{bg};font:800 76px/1.1 {bfont};padding:60px 70px;text-align:left}}\n"
            f".gtag{{margin-top:20px;font:900 52px {hfont};color:{acc};letter-spacing:.1em}}\n"
            ".glap{width:940px;margin:0 auto;perspective:1600px}.glap .gscr{height:660px;background:#f4f6fa;border:18px solid #23262b;border-bottom-width:26px;border-radius:30px 30px 8px 8px;transform:rotateX(8deg) rotateY(-14deg);transform-origin:50% 100%;padding:34px 42px;box-shadow:0 50px 90px rgba(0,0,0,.45);color:#222;text-align:left}\n"
            ".glap .gbase{height:38px;width:1060px;margin:0 -60px;background:linear-gradient(#d8dce3,#8f95a1);border-radius:0 0 46px 46px;transform:rotateX(8deg) rotateY(-14deg);box-shadow:0 30px 60px rgba(0,0,0,.4)}\n"
            f".gnav{{display:flex;gap:34px;align-items:center;font:500 32px {bfont};color:#667}}.gnav b{{margin-right:auto;font:800 40px {bfont};color:{acc}}}\n"
            f".gsb{{margin:40px 0 18px;border:4px solid {acc};border-radius:48px;padding:22px 34px;font:600 44px {bfont};color:#111;background:#fff;display:flex;align-items:center}}.gsb u{{width:4px;height:50px;background:{acc};margin-left:8px}}\n"
            f".gsug{{padding:20px 34px;font:500 38px {bfont};color:#444;border-bottom:2px solid #e3e6ec;background:#fff}}\n" + extra)


CSS.update({
 "lemo_keynote": r""".hero.front,.hero{font-family:'Inter',sans-serif!important;font-weight:800!important;letter-spacing:-.045em!important;text-transform:none;color:#fff!important;text-align:left!important;text-shadow:0 8px 40px rgba(0,0,0,.6)!important;line-height:.98!important}
.small{font-family:'JetBrains Mono',monospace!important;font-weight:700!important;font-size:34px!important;letter-spacing:.18em;text-transform:uppercase;color:#B7F34A!important;text-shadow:0 2px 12px rgba(0,0,0,.7)!important}
.bcap{background:rgba(14,16,22,.78)!important;color:#fff!important;backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.22);border-radius:999px!important;box-shadow:0 12px 40px rgba(0,0,0,.45)!important;font-family:'Inter',sans-serif!important;font-weight:500!important;text-transform:none;letter-spacing:0;font-style:normal!important}
.bcap::before{content:"";display:inline-block;width:14px;height:14px;border-radius:50%;background:#B7F34A;margin-right:18px;vertical-align:middle;box-shadow:0 0 14px #B7F34A}
""" + _lemo_css("radial-gradient(120% 70% at 50% 0%,#1d212b 0%,#0a0b0f 62%),#0a0b0f", "#f2f4f8", "#B7F34A", "#8a93a6", "'Inter',sans-serif", "'Inter',sans-serif", "letter-spacing:-.05em;text-transform:none;text-shadow:0 0 50px rgba(183,243,74,.25)",
                                  ".gfx::before{content:'';position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.05) 1px,transparent 1px);background-size:90px 90px;pointer-events:none}.gfx.white{background:#f4f5f8;color:#0a0b0f}.gfx.white .gs{color:#0a0b0f}.gfx.white .gv{color:#0a0b0f;text-shadow:none;background:linear-gradient(transparent 80%,#B7F34A 80%);padding:0 .08em}.gfx.white .gl{color:#5b6475}.gfx.white::before{display:none}\n"),
 "lemo_swiss": r""".hero.front,.hero{font-family:'Inter',sans-serif!important;font-weight:800!important;letter-spacing:-.03em!important;text-transform:lowercase;color:#fff!important;text-align:left!important;text-shadow:0 6px 30px rgba(0,0,0,.55)!important;line-height:.96!important}
.small{font-family:'Inter',sans-serif!important;font-weight:700!important;font-size:46px!important;background:#E30613;color:#fff!important;padding:.12em .4em!important;letter-spacing:-.01em;text-transform:lowercase;text-shadow:none!important}
.bcap{background:#fff!important;color:#111!important;border-radius:0!important;border-left:14px solid #E30613!important;box-shadow:none!important;backdrop-filter:none!important;font-family:'Inter',sans-serif!important;font-weight:700!important;text-transform:lowercase;letter-spacing:-.01em;font-style:normal!important}
""" + _lemo_css("#EAE9E5", "#111111", "#E30613", "#111111", "'Inter',sans-serif", "'Inter',sans-serif", "letter-spacing:-.05em;text-transform:lowercase;text-shadow:none",
                                  ".gfx::before{content:'';position:absolute;left:60px;right:60px;top:70px;height:14px;background:#111}.gfx .gcard{align-items:flex-start;text-align:left;padding-top:80px!important}.gfx .gl{font-size:44px}.gpill{align-self:stretch;width:auto}.gfx .gv,.gfx .gs{text-align:left}.gfx.dark,.gfx.white{background:#fff}.gpill{border-radius:0;border-width:6px}\n"),
 "lemo_deco": r""".hero.front,.hero{font-family:'Playfair Display',serif!important;font-weight:700!important;letter-spacing:.1em!important;text-transform:uppercase;color:#E6C27A!important;text-align:center!important;text-shadow:0 0 28px rgba(0,0,0,.7),0 4px 0 #7a5a1c!important;line-height:1!important}
.small{font-family:'Outfit',sans-serif!important;font-weight:600!important;font-size:40px!important;letter-spacing:.34em;text-transform:uppercase;color:#F3E9D0!important;text-shadow:0 2px 14px rgba(0,0,0,.7)!important}
.bcap{background:rgba(10,7,3,.88)!important;color:#F3E9D0!important;border:3px solid #D9B25F!important;outline:2px solid #D9B25F;outline-offset:6px;border-radius:0!important;box-shadow:none!important;backdrop-filter:none!important;font-family:'Outfit',sans-serif!important;font-weight:600!important;letter-spacing:.06em;text-transform:uppercase;font-style:normal!important}
""" + _lemo_css("radial-gradient(90% 60% at 50% 100%,#3a2a0c 0%,#0b0804 70%),#0b0804", "#F3E9D0", "#E6C27A", "#B8975A", "'Playfair Display',serif", "'Outfit',sans-serif", "letter-spacing:.04em;text-transform:uppercase;text-shadow:0 4px 0 #7a5a1c",
                                  ".gfx::before{content:'';position:absolute;inset:0;background:repeating-conic-gradient(from -90deg at 50% 100%,rgba(217,178,95,.12) 0 4deg,transparent 4deg 10deg);-webkit-mask-image:linear-gradient(180deg,transparent,#000 70%);mask-image:linear-gradient(180deg,transparent,#000 70%);pointer-events:none}.gfx::after{content:'';position:absolute;inset:36px;border:3px solid #D9B25F;outline:2px solid rgba(217,178,95,.55);outline-offset:8px;pointer-events:none}.gfx.white{background:#F3E9D0;color:#0b0804}.gfx.white .gv{color:#7a5a1c;text-shadow:none}.gfx.white .gs{color:#0b0804}.gpill{border-color:#D9B25F;border-radius:0}\n"),
 "lemo_pop": r""".hero.front,.hero{font-family:'League Gothic','Oswald',sans-serif!important;font-weight:400!important;letter-spacing:.01em!important;text-transform:uppercase;color:#FFD21F!important;-webkit-text-stroke:9px #141414;paint-order:stroke fill;text-shadow:9px 9px 0 #E4232B!important;text-align:left!important;line-height:.9!important}
.small{font-family:'Archivo Black',sans-serif!important;font-size:46px!important;background:#F8F2E2;color:#141414!important;border:5px solid #141414;box-shadow:9px 9px 0 #E4232B;padding:.1em .45em!important;transform:rotate(-2deg);text-transform:uppercase;text-shadow:none!important}
.bcap{background:#F8F2E2!important;color:#141414!important;border:5px solid #141414!important;border-radius:0!important;box-shadow:9px 9px 0 #E4232B!important;backdrop-filter:none!important;transform:rotate(-1.5deg);font-family:'Archivo Black',sans-serif!important;font-weight:400!important;text-transform:uppercase;letter-spacing:0;font-style:normal!important}
""" + _lemo_css("#E4232B radial-gradient(#b9161d 22%,transparent 24%) 0 0/46px 46px", "#141414", "#FFD21F", "#F8F2E2", "'League Gothic','Oswald',sans-serif", "'Archivo Black',sans-serif", "text-transform:uppercase;-webkit-text-stroke:8px #141414;paint-order:stroke fill;text-shadow:9px 9px 0 #1E62B0;letter-spacing:.01em",
                                  ".gfx.white{background:#F8F2E2 radial-gradient(#e6d7ae 22%,transparent 24%) 0 0/46px 46px;color:#141414}.gfx.white .gv{color:#E4232B;-webkit-text-stroke:8px #141414;text-shadow:9px 9px 0 #FFD21F}.gfx.white .gs{color:#141414}.gfx.dark{background:#1E62B0 radial-gradient(#174e8c 22%,transparent 24%) 0 0/46px 46px}.gpill{background:#F8F2E2;border-radius:0;box-shadow:9px 9px 0 #141414}\n"),
 "lemo_riso": r""".hero.front,.hero{font-family:'Archivo Black',sans-serif!important;font-weight:400!important;letter-spacing:-.02em!important;text-transform:uppercase;color:#FF48B0!important;text-shadow:6px 6px 0 #0078BF!important;mix-blend-mode:normal;text-align:left!important;line-height:.95!important}
.small{font-family:'Poppins',sans-serif!important;font-weight:700!important;font-size:44px!important;background:#F4EEE2;color:#0078BF!important;padding:.12em .4em!important;box-shadow:6px 6px 0 #FF48B0;text-shadow:none!important}
.bcap{background:#F4EEE2!important;color:#0078BF!important;border:4px solid #0078BF!important;border-radius:10px!important;box-shadow:7px 7px 0 #FF48B0!important;backdrop-filter:none!important;font-family:'Poppins',sans-serif!important;font-weight:600!important;text-transform:none;letter-spacing:0;font-style:normal!important}
""" + _lemo_css("#F4EEE2 radial-gradient(rgba(255,72,176,.28) 20%,transparent 22%) 0 0/34px 34px", "#0078BF", "#FF48B0", "#0078BF", "'Archivo Black',sans-serif", "'Poppins',sans-serif", "text-transform:uppercase;text-shadow:7px 7px 0 #0078BF;letter-spacing:-.02em",
                                  ".gfx.white{background:#F4EEE2}.gfx.dark{background:#0078BF radial-gradient(rgba(255,255,255,.18) 20%,transparent 22%) 0 0/34px 34px;color:#F4EEE2}.gfx.dark .gs,.gfx.dark .gl{color:#F4EEE2}.gpill{background:#F4EEE2;box-shadow:7px 7px 0 #FF48B0}\n"),
})
_html_pre_lemo = html
def html(style, dur, brand=None, chest=1260):
    if style in LEMO:
        return '<div id="lmgrad" class="clip" data-start="0" data-duration="%s" data-track-index="92" style="position:absolute;left:0;right:0;bottom:0;height:560px;z-index:2;pointer-events:none;background:linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,.55))"></div>' % dur
    return _html_pre_lemo(style, dur, brand, chest)


# ---------------------------------------------------------------- Search Spotlight (cloned from a Pinterest explainer reel)
IDS = IDS + ("searchlight",)
GRADE.update({"searchlight": {"exposure": -0.12, "contrast": 1.08, "saturation": 1.0, "hue": 0.0}})
BL.update({"searchlight": [0.1, 0.22]})
BLOOM.update({"searchlight": "\n#bloom{background:#EFEFEA}\n"})
CSS.update({"searchlight": r"""
#aroll,#cut{top:400px!important;height:1520px!important;object-fit:cover;object-position:50% 0%}
#root,body{background:radial-gradient(70% 30% at 85% 4%,#4a2a18 0%,rgba(74,42,24,0) 100%),linear-gradient(180deg,#1c110b,#0a0605)}
.hero.front,.hero{font-family:'Inter',sans-serif!important;font-weight:800!important;letter-spacing:-.03em!important;color:#fff!important;text-align:center!important;text-shadow:0 6px 30px rgba(0,0,0,.6)!important}
.small{font-family:'Inter',sans-serif!important;font-weight:600!important;color:#fff!important;font-size:50px!important;text-shadow:0 2px 14px rgba(0,0,0,.6)!important}
.bcap{background:rgba(16,17,20,.86)!important;color:#fff!important;border-radius:999px!important;border:1px solid rgba(255,255,255,.16);box-shadow:0 10px 36px rgba(0,0,0,.4)!important;font-family:'Inter',sans-serif!important;font-weight:600!important;text-transform:none;letter-spacing:0;font-style:normal!important;backdrop-filter:blur(10px)}
/* top copy: small lead, big orange key phrase, grey tail; every word lights up as it is spoken */
.slcopy{position:absolute;left:50px;width:980px;z-index:12;text-align:center;font-family:'Inter',sans-serif;pointer-events:none}
.slcopy .l1{font:600 56px/1.15 'Inter',sans-serif;color:#fff;margin-bottom:4px}
.slcopy .l2{white-space:nowrap;font:800 112px/1.02 'Inter',sans-serif;letter-spacing:-.035em;background:linear-gradient(180deg,#FFC29A 0%,#FF7A33 46%,#FF5A1F 100%);-webkit-background-clip:text;background-clip:text;color:transparent;filter:drop-shadow(0 0 26px rgba(255,106,43,.45));margin:2px 0}
.slcopy .l2 .w{background:inherit;-webkit-background-clip:text;background-clip:text;color:transparent}
.slcopy .l3{font:600 50px/1.15 'Inter',sans-serif;color:#d9d9d9;margin-top:6px}
.slcopy.dark .l1,.slcopy.dark .l3{text-shadow:0 3px 18px rgba(0,0,0,.75)}
.slcopy.light .l1{color:#16161a}.slcopy.light .l3{color:#6b6b70}
.slchip{position:absolute;z-index:12;display:flex;align-items:center;gap:12px;height:60px;padding:0 26px 0 8px;border-radius:999px;background:#101114;box-shadow:0 8px 24px rgba(0,0,0,.4);border:1px solid rgba(255,255,255,.14)}
.slchip i{width:38px;height:38px;border-radius:50%;background:#2a2c33;display:flex;align-items:center;justify-content:center}
.slchip b{font:800 26px 'Inter',sans-serif;letter-spacing:.12em;color:#fff;text-transform:uppercase}
.slsearch{position:absolute;left:70px;width:940px;z-index:12}
.slsearch .bar{height:112px;border-radius:999px;background:#0e0f12;border:1px solid rgba(255,255,255,.14);box-shadow:0 18px 50px rgba(0,0,0,.5);display:flex;align-items:center;padding:0 34px 0 22px;gap:22px}
.slsearch .bar i{width:68px;height:68px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;flex:none}
.slsearch .q{font:600 44px 'Inter',sans-serif;color:#f4f4f6;white-space:nowrap;overflow:hidden}
.slsearch .bar s{width:4px;height:56px;background:#fff;margin-left:-14px;flex:none;text-decoration:none}
.slsearch .res{margin-top:16px;padding:18px;border-radius:34px;background:#101114;border:1px solid rgba(255,255,255,.12);box-shadow:0 18px 50px rgba(0,0,0,.5)}
.slsearch .rw{display:flex;align-items:center;gap:20px;height:64px;padding:0 24px;border-radius:16px;border:2px solid transparent;font:700 32px 'Inter',sans-serif;color:#cfd0d6}
.slsearch .rw.on{border-color:#fff;color:#fff;background:rgba(255,255,255,.06)}
.slsearch .rw em{font:700 28px 'Inter',sans-serif;font-style:normal;color:#8a8c95;width:32px}
.slsearch .rw span{flex:none}.slsearch .rw u{flex:1;height:12px;border-radius:6px;background:rgba(255,255,255,.14);text-decoration:none}
.slpill{position:absolute;z-index:11;display:flex;align-items:center;gap:10px;height:56px;padding:0 24px 0 8px;border-radius:999px;background:rgba(16,17,20,.88);border:1px solid rgba(255,255,255,.16);box-shadow:0 8px 22px rgba(0,0,0,.45);font:600 28px 'Inter',sans-serif;color:#f1f1f4;white-space:nowrap}
.slpill i{width:40px;height:40px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center}.slpill i svg{width:26px;height:26px}
/* real photo card */
.slphoto{position:absolute;left:70px;width:940px;z-index:12;border-radius:38px;overflow:hidden;border:5px solid #fff;box-shadow:0 22px 60px rgba(0,0,0,.55);background:#222}
.slphoto img{width:100%;height:100%;object-fit:cover;display:block}
.slphoto .cp{position:absolute;left:22px;bottom:22px;padding:10px 24px;border-radius:999px;background:rgba(16,17,20,.86);color:#fff;font:700 30px 'Inter',sans-serif;border:1px solid rgba(255,255,255,.2)}
/* white cards with a soft peach glow */
.gfx{background:radial-gradient(60% 38% at 88% 6%,rgba(246,200,170,.9) 0%,rgba(246,220,203,0) 100%),rgba(239,239,234,.93);-webkit-backdrop-filter:grayscale(1) blur(22px);backdrop-filter:grayscale(1) blur(22px);color:#16161a;overflow:hidden}
.gfx .garrow{width:70px;height:150px}.gfx .gcardb.t2.gchips{padding:40px 48px}.gfx .blob{display:none!important}.gfx *{box-sizing:border-box}
.gfx .gwrap{position:absolute!important;left:0;right:0;top:0;bottom:0;width:100%!important;display:flex;align-items:center;justify-content:center}
.gfx .gcard{background:none!important;border:none!important;box-shadow:none!important;backdrop-filter:none!important;padding:0 60px!important;width:100%!important;max-width:none!important;margin:0!important;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:34px;text-align:center}
.gfx .gl{font:600 66px/1.15 'Inter',sans-serif;color:#16161a;letter-spacing:0;text-transform:none}
.gfx .gv{font-family:'Inter',sans-serif;font-weight:800;color:#16161a;letter-spacing:-.035em;line-height:1;text-shadow:none;white-space:normal;text-transform:none}
.gfx .gs{font:600 56px/1.2 'Inter',sans-serif;color:#7a7a80}
.gfx .gname{white-space:nowrap;font:800 130px/1 'Inter',sans-serif;letter-spacing:-.04em;color:#16161a;text-align:center}
.gfx .gname b{background:linear-gradient(180deg,#FF8A4C,#FF5A1F);-webkit-background-clip:text;background-clip:text;color:transparent;font-weight:800}
.gfx .gwave{width:640px;height:32px;margin-top:-30px}
.gfx .gcardb{width:900px;border:4px solid #16161a;border-radius:38px;background:#fff;padding:52px 56px;text-align:left;display:flex;align-items:baseline;gap:30px;box-shadow:0 16px 40px rgba(60,40,20,.08)}
.gfx .gcardb .gbig{font:800 124px/1 'Inter',sans-serif;letter-spacing:-.04em;color:#16161a;white-space:nowrap}
.gfx .gcardb .gsm{font:600 48px/1.14 'Inter',sans-serif;color:#16161a}.gfx .gcardb .gsm.only{font:700 56px/1.14 'Inter',sans-serif}
.gfx .gcardb.t2{display:block}.gfx .gcardb.t2 .gsm{margin-top:14px}
.gpill{width:880px;max-width:100%;border:3px solid #16161a;border-radius:34px;padding:30px 44px;font:700 56px/1.1 'Inter',sans-serif;color:#16161a;text-align:left;background:#fff}
.gband{width:1080px;margin:0 -60px;background:#16161a;color:#fff;font:800 76px/1.1 'Inter',sans-serif;padding:60px 70px;text-align:left}
.gtag{margin-top:20px;font:800 50px 'Inter',sans-serif;color:#FF6A2B;letter-spacing:.06em}
.gfx.dark{background:linear-gradient(180deg,#1e1410,#0a0605);color:#fff}.gfx.dark .gl,.gfx.dark .gname,.gfx.dark .gv{color:#fff}
"""})
_html_pre_sl = html
def html(style, dur, brand=None, chest=1260):
    if style == "searchlight":
        return '<div id="slgrad" class="clip" data-start="0" data-duration="%s" data-track-index="92" style="position:absolute;left:0;right:0;top:0;height:760px;z-index:2;pointer-events:none;background:linear-gradient(180deg,rgba(14,8,4,.74),rgba(14,8,4,0))"></div>' % dur
    return _html_pre_sl(style, dur, brand, chest)
