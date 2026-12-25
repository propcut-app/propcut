"""Context icons for the icon tiles of Neon Pulse and Studio Cut: each tile shows an icon that matches what the speaker is talking about."""
import re

_SW = 'fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {
    "dollar": '<circle cx="12" cy="12" r="9"/><path d="M14.8 9c-.4-1-1.5-1.6-2.8-1.6-1.6 0-2.7.9-2.7 2s.9 1.7 2.7 2.1c1.8.4 2.9 1 2.9 2.2s-1.2 2.1-2.9 2.1c-1.4 0-2.5-.6-3-1.7M12 5.8v1.6m0 9.2v1.6"/>',
    "percent": '<path d="M19 5 5 19"/><circle cx="7" cy="7" r="2.4"/><circle cx="17" cy="17" r="2.4"/>',
    "card": '<rect x="3" y="5.5" width="18" height="13" rx="2.5"/><path d="M3 10h18M6.5 15h4"/>',
    "bank": '<path d="M3 9.5 12 4l9 5.5M5 10v8m4-8v8m6-8v8m4-8v8M3 20h18"/>',
    "chart": '<path d="M4 20V4m0 16h16"/><path d="m7.5 15 3.5-4 3 2.5 4.5-6"/>',
    "home": '<path d="M3.5 11 12 4l8.5 7M6 9.5V20h12V9.5M10 20v-5h4v5"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="m11 12 8-8m-3 3 2.5 2.5M14 9l2 2"/>',
    "shield": '<path d="M12 3 5 6v5.5c0 4.3 2.9 7.6 7 9.5 4.1-1.9 7-5.2 7-9.5V6l-7-3Z"/><path d="m9 12 2.2 2.2L15.5 10"/>',
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12.3 2.8 2.8L16.2 9.5"/>',
    "pin": '<path d="M12 21s7-6.2 7-11.5A7 7 0 0 0 5 9.5C5 14.8 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "camera": '<path d="M4 8h3l1.6-2.5h6.8L17 8h3v11H4V8Z"/><circle cx="12" cy="13" r="3.6"/>',
    "user": '<circle cx="12" cy="8" r="3.8"/><path d="M4.5 20c.8-4 3.6-6 7.5-6s6.7 2 7.5 6"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4m8-4v4"/>',
    "tag": '<path d="M3.5 12.5V4.5h8l9 9-8 8-9-9Z"/><circle cx="8" cy="9" r="1.3"/>',
    "doc": '<path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    "bolt": '<path d="M13 2.5 5 13.5h6l-1 8 8-11h-6l1-8Z"/>',
    "star": '<path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9L12 16.9 6.8 19.7l1-5.9L3.5 9.7l5.9-.8L12 3.5Z"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    "bulb": '<path d="M9 18h6m-5 3h4M12 3a6.5 6.5 0 0 0-3.7 11.8c.5.4.7 1 .7 1.7V17h6v-.5c0-.7.2-1.300.7-1.700A6.500 6.500 0 0 0 12 3Z"/>',
}
RULES = [
    ("percent", r"%|percent|\brate|apr\b|interest|yield|rates"),
    ("dollar", r"\$|dollar|cash|money|payment|\bpay\b|price|cost|\bfees?\b|earn|income|\brent|budget|saving|commission"),
    ("card", r"\bcards?\b|debit|credit|checking|account"),
    ("bank", r"\bbanks?\b|brokerage|fdic|branch|fidelity|sofi|\bfund|deposit|insured"),
    ("chart", r"market|stock|invest|growth|return|trend|chart|\bdata\b|stat|inventory|appreciat"),
    ("home", r"\bhomes?\b|house|propert|listing|bedroom|kitchen|apartment|condo|real estate|neighbou?rhood|square feet|office|space"),
    ("key", r"\bkeys?\b|\bbuy|closing|move in|offer|mortgage|loan|lease"),
    ("shield", r"insur|protect|\bsafe|secur|guarantee|risk|catch"),
    ("phone", r"\bapp\b|mobile|phone|\bcall\b|\btext\b|online|\bdm\b|\blink|website"),
    ("clock", r"\btime\b|today|\bnow\b|\bfast|quick|minute|\bdays?\b|week|\byear|deadline|hours?"),
    ("pin", r"location|\barea\b|\bcity\b|street|\bnear|local|\bmap\b|address|tour|walk|downtown|parking"),
    ("camera", r"photo|video|camera|drone|shoot|footage"),
    ("calendar", r"schedule|appointment|\bdate\b|open house|\bbook\b|calendar|month"),
    ("tag", r"\bsale\b|\bsold\b|discount|\bdeal\b|list price|\btag\b"),
    ("doc", r"contract|paper|\bform\b|document|tutorial|guide|\bsteps?\b|checklist|learn|requirement"),
    ("user", r"\byou\b|client|people|family|buyer|seller|\bagent|team|customer|realtor"),
    ("bolt", r"power|boost|automatic|instant"),
    ("star", r"\bbest\b|\btop\b|luxury|premium|review|rated|better"),
    ("target", r"\bgoal|focus|\bplan\b|strategy"),
    ("bulb", r"\btips?\b|idea|advice|secret|trick|understand|\bknow\b"),
    ("check", r"\bfree\b|\bno\b|\bzero\b|\beasy|simple|approve|benefit|perk|absolutely|\bsame\b"),
]
FALLBACK = ["check", "star", "bolt", "user", "target"]

_OK = re.compile(r"<(path|circle|rect|line|polyline|polygon|ellipse)\b[^<>]*?/?>", re.I)
_ATTR = re.compile(r'\s(?:d|cx|cy|r|rx|ry|x|y|x1|y1|x2|y2|width|height|points|transform|fill|stroke|stroke-width|opacity)="[^"<>]*"', re.I)
def clean(raw):
    """icons that Claude draws for the video's own topics: keep only simple shape tags and geometry attributes (24x24 grid, white stroke is applied by the tile)"""
    out = []
    for m in _OK.finditer(str(raw)):
        tag = m.group(1).lower(); attrs = "".join(_ATTR.findall(m.group(0)))
        if attrs: out.append(f"<{tag}{attrs}/>")
    return "".join(out)

def svg(item, size=64):
    inner = ICONS[item] if isinstance(item, str) else item[1]
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" {_SW}>{inner}</svg>'

def pick(text, n, custom=()):
    """the n icons for this part of the video: icons Claude drew for the scenes first, then the built-in ones whose topics appear earliest in the text, then generic ones"""
    out = []
    for c in custom:
        inner = clean(c.get("svg", "")) if isinstance(c, dict) else ""
        if inner and ("raw", inner) not in out: out.append(("raw", inner))
    t = text.lower(); hits = []
    for name, rx in RULES:
        m = re.search(rx, t)
        if m: hits.append((m.start(), name))
    for _, name in sorted(hits):
        if name not in out: out.append(name)
    for f in FALLBACK:
        if len(out) >= n: break
        if f not in out: out.append(f)
    return out[:n]


# ---- scenery: a backdrop Claude draws for THIS video's topic (1080x1920 canvas), sanitized
_WT = r"(?:rect|circle|ellipse|path|polygon|polyline|line|g|defs|linearGradient|radialGradient|stop)"
_WA = r"(?:id|x|y|width|height|cx|cy|r|rx|ry|d|points|x1|y1|x2|y2|fill|stroke|stroke-width|opacity|fill-opacity|transform|offset|stop-color|stop-opacity|gradientTransform|stroke-linecap|stroke-linejoin|stroke-dasharray)"
_WTAG = re.compile(r"<(/?)(" + _WT + r")((?:\s+" + _WA + r"\s*=\s*\"[^\"<>]*\")*)\s*(/?)>", re.I)
def scenery(raw):
    out = []
    for m in _WTAG.finditer(str(raw or "")):
        attrs = m.group(3)
        if re.search(r"url\((?!#)|javascript|data:|href", attrs, re.I): continue
        out.append("<%s%s%s%s>" % (m.group(1), m.group(2), attrs, m.group(4)))
    return "".join(out)
