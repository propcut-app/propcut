"""Search Spotlight overlays (cloned from a Pinterest explainer reel): three-tier top copy that lights up word by word,
a dark label chip, a typed search bar with a results panel, and a cluster of floating search pills.
Each builder returns (html, js); the build script appends them to the page and the timeline."""
import html as _h, json

SEARCH_ICON = ('<svg viewBox="0 0 24 24" width="34" height="34"><circle cx="10" cy="10" r="6.2" stroke="#FF6A2B" stroke-width="2.8" fill="none"/>'
               '<path d="M15 15l6 6" stroke="#FF6A2B" stroke-width="3" stroke-linecap="round"/></svg>')
USER_ICON = ('<svg viewBox="0 0 24 24" width="26" height="26"><circle cx="12" cy="8" r="4" fill="#fff"/><path d="M4 21c1-5 5-7 8-7s7 2 8 7z" fill="#fff"/></svg>')
E = lambda x: _h.escape(str(x), quote=True)


def _words(text, cls, idx):
    out = []
    for w in str(text).split():
        out.append(f'<span class="w {cls}" data-i="{idx[0]}">{E(w)}</span>'); idx[0] += 1
    return " ".join(out)


def copy_block(tag, s0, e0, ov):
    """lead (small) / key (big, orange) / tail (small, grey): every word starts dim and lights up as it is spoken"""
    top = int(ov.get("y", 170)); d = round(e0 - s0, 2); idx = [0]
    l1 = _words(ov.get("lead", ""), "a", idx); l2 = _words(ov.get("key", ""), "k", idx); l3 = _words(ov.get("tail", ""), "c", idx); n = idx[0]
    ks = ov.get("key", ""); fs = int(ov.get("fs") or max(64, min(118, int(1000 / max(1, len(ks)) * 1.5))))
    htm = (f'<div id="slc{tag}" class="slcopy {E(ov.get("tone", "dark"))} clip" data-start="{s0}" data-duration="{d}" data-track-index="64" style="top:{top}px">'
           + (f'<div class="l1">{l1}</div>' if l1 else "") + (f'<div class="l2" style="font-size:{fs}px">{l2}</div>' if l2 else "") + (f'<div class="l3">{l3}</div>' if l3 else "") + '</div>')
    lit0, lit1 = ov.get("lit") or [s0 + .25, e0 - .45]
    js = (f'tl.fromTo("#slc{tag}",{{opacity:0,y:26}},{{opacity:1,y:0,duration:.34,ease:"power3.out",immediateRender:false}},{s0 + .04});'
          f'tl.fromTo("#slc{tag} .w",{{filter:"grayscale(1) opacity(.34)"}},{{filter:"grayscale(0) opacity(1)",duration:.18,ease:"none",stagger:{round(max(.05, (lit1 - lit0) / max(n, 1)), 3)},immediateRender:false}},{round(lit0, 2)});')
    return htm, js


def chip_block(tag, s0, e0, ov):
    d = round(e0 - s0, 2); y = int(ov.get("y", 1010)); x = int(ov.get("x", 40)); at = round(s0 + float(ov.get("at", .3)), 2)
    htm = f'<div id="slh{tag}" class="slchip clip" data-start="{s0}" data-duration="{d}" data-track-index="65" style="top:{y}px;left:{x}px"><i>{USER_ICON}</i><b>{E(ov.get("text", ""))}</b></div>'
    js = f'tl.fromTo("#slh{tag}",{{opacity:0,x:-40,scale:.9}},{{opacity:1,x:0,scale:1,duration:.3,ease:"back.out(1.8)",immediateRender:false}},{at});'
    return htm, js


def search_block(tag, s0, e0, ov):
    d = round(e0 - s0, 2); y = int(ov.get("y", 1090)); at = round(s0 + float(ov.get("at", .5)), 2); q = str(ov.get("query", ""))
    chars = "".join(f'<span class="ch">{E(c) if c != " " else "&nbsp;"}</span>' for c in q)
    res = ov.get("results") or []; hi = ov.get("highlight")
    rows = "".join(f'<div class="rw{" on" if hi is not None and j == int(hi) else ""}"><em>{j + 1}</em><span>{E(r)}</span><u></u></div>' for j, r in enumerate(res))
    htm = (f'<div id="sls{tag}" class="slsearch clip" data-start="{s0}" data-duration="{d}" data-track-index="66" style="top:{y}px">'
           f'<div class="bar"><i>{SEARCH_ICON}</i><span class="q">{chars}</span><s></s></div>' + (f'<div class="res">{rows}</div>' if res else "") + '</div>')
    type_t = round(at + .35, 2); per = round(min(.06, max(.02, float(ov.get("type_s", 1.4)) / max(len(q), 1))), 3); done = round(type_t + per * len(q), 2)
    js = (f'tl.fromTo("#sls{tag}",{{opacity:0,y:34,scale:.96}},{{opacity:1,y:0,scale:1,duration:.34,ease:"power3.out",immediateRender:false}},{at});'
          f'tl.fromTo("#sls{tag} .ch",{{opacity:0}},{{opacity:1,duration:.01,stagger:{per},immediateRender:false}},{type_t});'
          f'tl.fromTo("#sls{tag} .bar s",{{opacity:1}},{{opacity:0,duration:.28,repeat:{max(1, int((d - .5) / .56))},yoyo:true,ease:"steps(1)"}},{at + .2});')
    if res:
        js += (f'tl.fromTo("#sls{tag} .rw",{{opacity:0,y:18}},{{opacity:1,y:0,duration:.26,stagger:.09,ease:"power2.out",immediateRender:false}},{round(done + .2, 2)});'
               f'tl.fromTo("#sls{tag} .rw u",{{scaleX:0}},{{scaleX:1,duration:.5,stagger:.09,ease:"power2.out",transformOrigin:"0 50%",immediateRender:false}},{round(done + .3, 2)});')
    return htm, js


SPOTS = [(30, 1330), (260, 1420), (40, 1510), (240, 1600), (590, 1340), (700, 1430), (600, 1520), (710, 1610)]


def chips_block(tag, s0, e0, ov):
    d = round(e0 - s0, 2); at = round(s0 + float(ov.get("at", .4)), 2); items = (ov.get("items") or [])[:len(SPOTS)]
    pills = "".join(f'<div id="slp{tag}_{j}" class="slpill clip" data-start="{s0}" data-duration="{d}" data-track-index="{67 + j}" style="left:{SPOTS[j][0]}px;top:{SPOTS[j][1]}px"><i>{SEARCH_ICON}</i>{E(t)}</div>' for j, t in enumerate(items))
    js = "".join(f'tl.fromTo("#slp{tag}_{j}",{{opacity:0,scale:.5,y:24}},{{opacity:1,scale:1,y:0,duration:.3,ease:"back.out(2)",immediateRender:false}},{round(at + .16 * j, 2)});tl.to("#slp{tag}_{j}",{{y:-10,duration:{max(.3, round(d - .16 * j - .6, 2))},ease:"sine.inOut"}},{round(at + .16 * j + .3, 2)});' for j in range(len(items)))
    return pills, js


def photo_block(tag, s0, e0, ov):
    """a real photo of the place, in a white-bordered rounded card under the speaker's chin, with a small caption pill"""
    if not ov.get("src"): return "", ""
    d = round(e0 - s0, 2); y = int(ov.get("y", 1300)); h = int(ov.get("h", 450)); at = round(s0 + float(ov.get("at", .5)), 2)
    cap = f'<b class="cp">{E(ov["caption"])}</b>' if ov.get("caption") else ""
    htm = f'<div id="slf{tag}" class="slphoto clip" data-start="{s0}" data-duration="{d}" data-track-index="75" style="top:{y}px;height:{h}px"><img src="{E(ov["src"])}" alt="">{cap}</div>'
    js = (f'tl.fromTo("#slf{tag}",{{opacity:0,y:70,scale:.94}},{{opacity:1,y:0,scale:1,duration:.4,ease:"power3.out",immediateRender:false}},{at});'
          f'tl.fromTo("#slf{tag} img",{{scale:1.16}},{{scale:1.02,duration:{max(.5, round(d - float(ov.get("at", .5)), 2))},ease:"none",immediateRender:false}},{at});')
    return htm, js


BUILDERS = {"photo": photo_block, "copy": copy_block, "chip": chip_block, "search": search_block, "chips": chips_block}


def build(tag, s0, e0, ov):
    f = BUILDERS.get(ov.get("type"))
    return f(tag, s0, e0, ov) if f else ("", "")
