"""Each editing style is its own 'world': a full-bleed drawn backdrop (SVG gradients and soft shapes, no lines or frames)
plus a different treatment of the speaker (rounded card, arch, cinema bars). Everything is drawn here, nothing is stock or AI-generated."""
def _g(i, a, b, ang=160): return '<linearGradient id="%s" gradientTransform="rotate(%d .5 .5)"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>' % (i, ang, a, b)
def _bg(defs, body): return '<defs>%s</defs>%s' % (defs, body)
WORLD = {
 "cleantypo": dict(inset=(150, 56, 330, 56), r=52, art=_bg(_g("a", "#f4efe6", "#dfe6ee"),
    '<rect width="1080" height="1920" fill="url(#a)"/><circle cx="900" cy="1700" r="380" fill="#ffd9c2" opacity=".6"/><circle cx="120" cy="80" r="300" fill="#cfe0ff" opacity=".7"/>')),
 "studiocut": dict(inset=(210, 70, 270, 70), r=30, art=_bg(_g("a", "#f6e7cf", "#efc99a"),
    '<rect width="1080" height="1920" fill="url(#a)"/><circle cx="880" cy="1750" r="320" fill="#f08a24" opacity=".85"/><circle cx="170" cy="150" r="130" fill="#fff" opacity=".7"/><rect x="60" y="1700" width="280" height="170" rx="34" fill="#1a1a1a"/>')),
 "neonpulse": dict(inset=(120, 34, 380, 34), r=44, art=_bg('<radialGradient id="a" cx=".5" cy=".85" r=".7"><stop offset="0" stop-color="#2c4a00"/><stop offset="1" stop-color="#050805"/></radialGradient><radialGradient id="b"><stop offset="0" stop-color="#e4ff2a" stop-opacity=".55"/><stop offset="1" stop-color="#e4ff2a" stop-opacity="0"/></radialGradient>',
    '<rect width="1080" height="1920" fill="url(#a)"/><circle cx="540" cy="1760" r="420" fill="url(#b)"/><circle cx="120" cy="40" r="260" fill="url(#b)" opacity=".5"/>')),
 "violetpop": dict(inset=(250, 70, 300, 70), r=110, art=_bg(_g("a", "#3b0f9e", "#b04cff", 150) + '<radialGradient id="o"><stop offset="0" stop-color="#fff" stop-opacity=".9"/><stop offset=".5" stop-color="#c8a2ff" stop-opacity=".5"/><stop offset="1" stop-color="#7a3df0" stop-opacity=".2"/></radialGradient>',
    '<rect width="1080" height="1920" fill="url(#a)"/><circle cx="880" cy="170" r="120" fill="url(#o)"/><circle cx="150" cy="1700" r="170" fill="url(#o)"/><circle cx="960" cy="1780" r="60" fill="url(#o)"/><circle cx="80" cy="120" r="44" fill="url(#o)"/>')),
 "podcastgold": dict(inset=(190, 90, 330, 90), r=36, art=_bg('<radialGradient id="a" cx=".5" cy=".4" r=".9"><stop offset="0" stop-color="#6b4417"/><stop offset="1" stop-color="#140d06"/></radialGradient>',
    '<rect width="1080" height="1920" fill="url(#a)"/><rect x="0" y="1640" width="1080" height="280" fill="#0c0804" opacity=".7"/><circle cx="540" cy="1790" r="64" fill="none" stroke="#e8b04a" stroke-width="10"/><rect x="516" y="1745" width="48" height="70" rx="24" fill="#e8b04a"/>')),
 "noirdoc": dict(inset=(250, 0, 250, 0), r=0, art=_bg('<radialGradient id="a" cx=".5" cy=".5" r=".8"><stop offset="0" stop-color="#0b1f24"/><stop offset="1" stop-color="#000"/></radialGradient>',
    '<rect width="1080" height="1920" fill="url(#a)"/>')),
 "cyantour": dict(inset=(150, 60, 440, 60), r=76, art=_bg(_g("a", "#021a2e", "#0aa7c7", 170) + '<radialGradient id="c"><stop offset="0" stop-color="#7ff6ff" stop-opacity=".85"/><stop offset="1" stop-color="#00e5ff" stop-opacity="0"/></radialGradient>',
    '<rect width="1080" height="1920" fill="url(#a)"/><circle cx="540" cy="1750" r="460" fill="url(#c)"/><path d="M0 1650C220 1560 420 1700 640 1630S960 1560 1080 1610V1920H0Z" fill="#021a2e" opacity=".55"/><circle cx="930" cy="150" r="90" fill="url(#c)"/>')),
}
def css(style):
    w = WORLD.get(style)
    if not w: return ""
    t, r, b, l = w["inset"]
    return "#aroll,#cut{clip-path:inset(%dpx %dpx %dpx %dpx round %dpx)}\n" % (t, r, b, l, w["r"])
def html(style, dur):
    w = WORLD.get(style)
    if not w: return ""
    return ('<svg id="styleart" class="clip" data-start="0" data-duration="%s" data-track-index="91" viewBox="0 0 1080 1920" '
            'style="position:absolute;left:0;top:0;width:1080px;height:1920px;z-index:0;pointer-events:none">%s</svg>' % (dur, w["art"]))
