#!/usr/bin/env python3
"""Synthesize the royalty-free sound library locally (no downloads, no licences to track).

Usage: make_sound_assets.py <assets_dir> [--duration 45]
Writes  <assets_dir>/sfx/<name>.wav + sfx/manifest.json   (one-shot effects)
        <assets_dir>/music/<mood>.wav                     (looping-free beds, one per mood)

Every effect has a "peak" time in manifest.json: the moment of its loudest hit, so the mixer can
land that moment exactly on the visual event (a whoosh peaks at the cut, not before it).
Everything is seeded, so the same call always produces the same files.
"""
import argparse, json, pathlib
import numpy as np
from scipy.io import wavfile

SR = 44100
rng = np.random.default_rng(7)


def t_(d): return np.arange(int(SR * d)) / SR
def norm(x, peak=0.9): return x / (np.max(np.abs(x)) + 1e-9) * peak
def env_exp(n, k): return np.exp(-np.arange(n) / SR * k)
def fade(x, a=0.004, b=0.01):
    na, nb = int(SR * a), int(SR * b)
    x = x.copy(); x[:na] *= np.linspace(0, 1, na); x[-nb:] *= np.linspace(1, 0, nb); return x


def lp_sweep(x, f0, f1):
    """one-pole low-pass whose cutoff glides f0->f1 (Hz); gives the 'air moving' feel of a whoosh"""
    f = np.linspace(f0, f1, len(x)); a = 1 - np.exp(-2 * np.pi * f / SR)
    y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s += a[i] * (x[i] - s); y[i] = s
    return y


def hp(x, f=200):
    a = 1 - np.exp(-2 * np.pi * f / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)):
        s += a * (x[i] - s); y[i] = x[i] - s
    return y


def svf_sweep(x, f0, f1, q=1.4, mode="bp"):
    """state-variable filter with a gliding centre frequency (exponential). Resonant band-pass = the 'swish' of a pro whoosh"""
    n = len(x); f = f0 * (f1 / f0) ** (np.arange(n) / n); g = 2 * np.sin(np.pi * np.minimum(f, SR * .14) / SR)   # capped: this simple filter is unstable above ~0.15 fs
    lo = bp = 0.0; out = np.empty(n); k = 1 / q
    for i in range(n):
        lo += g[i] * bp; hi = x[i] - lo - k * bp; bp += g[i] * hi; out[i] = bp if mode == "bp" else lo
    assert np.all(np.isfinite(out)), 'filter blew up'
    return out


def reverb(x, tail=0.28, wet=0.18):
    """tiny room: decaying-noise impulse response, keeps swooshes from sounding dry/synthetic"""
    n = int(SR * tail); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 14); ir[0] = 0
    wetsig = np.convolve(x, ir) * (wet / (np.sqrt(np.sum(ir ** 2)) + 1e-9)) * 4   # length len(x)+n-1
    y = np.zeros(len(wetsig)); y[:len(x)] += x; y += wetsig
    return y


def shape(n, attack, curve=1.0):
    """smooth swell: rises over `attack` fraction with a sine^2 curve, falls quickly. Peak at `attack`."""
    t = np.linspace(0, 1, n); up = np.sin(np.clip(t / attack, 0, 1) * np.pi / 2) ** 2
    dn = np.cos(np.clip((t - attack) / (1 - attack), 0, 1) * np.pi / 2) ** (2.2 * curve)
    return up * dn


def whoosh(d=0.6, peak_at=0.55, lo=380, hi=5200, soft=1.0, air=0.55):
    n = int(SR * d); noise = rng.standard_normal(n)
    body = svf_sweep(noise, lo, hi, 1.3) ; airy = hp(svf_sweep(noise, hi * .5, hi * 1.5, .8), 2500) * air
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(160, 900, n)) / SR) * 0.07     # faint pitch rise
    y = (body + airy + tone) * shape(n, peak_at)
    y = reverb(fade(y, 0.012, 0.06), 0.25, 0.16)
    return norm(y * soft, 0.9), d * peak_at


def impact(d=0.8):
    """soft sub-boom, no harsh crack: pleasant under speech"""
    n = int(SR * d); t = np.arange(n) / SR
    f = 42 + 70 * np.exp(-t * 20); body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 6.5)
    thump = lp_sweep(rng.standard_normal(n), 1800, 300) * env_exp(n, 55) * 0.25
    return norm(fade(body + thump, 0.002, 0.1)), 0.0


def pop(d=0.2):
    """bubble pop: quick upward chirp, round, with a tiny click"""
    n = int(SR * d); t = np.arange(n) / SR
    f = 380 + 1250 * (1 - np.exp(-t * 90)); ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t * 38) + 0.18 * np.sin(2 * ph) * np.exp(-t * 60)
    y[:int(.002 * SR)] += lp_sweep(rng.standard_normal(int(.002 * SR)), 6000, 3000) * .3
    return norm(fade(lp_sweep(y, 7000, 7000), 0.0008, 0.04), 0.9), 0.006


def tick(d=0.07):
    n = int(SR * d); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 110) + 0.2 * lp_sweep(rng.standard_normal(n), 4000, 2000) * np.exp(-t * 150)
    return norm(fade(y, 0.0005, 0.01), 0.6), 0.0


def shimmer(d=1.0):
    n = int(SR * d); t = np.arange(n) / SR; y = np.zeros(n)
    for f, g in [(1046, 1), (1568, .7), (2093, .5), (3136, .22)]:
        for det in (-1.8, 0, 1.8): y += g * np.sin(2 * np.pi * (f + det) * t) * np.exp(-t * 4.8)
    y *= np.minimum(1, t / 0.02)
    return norm(fade(reverb(y, .3, .2)[:n], 0.001, 0.18), 0.7), 0.02


def ding(d=0.9):
    n = int(SR * d); t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * 1760 * t) + .35 * np.sin(2 * np.pi * 1760 * 2.76 * t) * np.exp(-t * 6)) * np.exp(-t * 5)
    y *= np.minimum(1, t / 0.003)
    return norm(fade(reverb(y, .25, .15)[:n], 0.001, 0.15), 0.7), 0.003


def riser(d=1.2):
    n = int(SR * d); y = svf_sweep(rng.standard_normal(n), 300, 7500, 1.6)
    y *= np.linspace(0.04, 1, n) ** 2.4
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(200, 1100, n)) / SR) * np.linspace(0, .3, n) ** 1.5
    return norm(fade(hp(y, 250) + tone, 0.01, 0.03)), d - 0.03


def swoosh(d=0.3):
    """short bright swish, the kind used between quick cuts in viral edits"""
    return whoosh(d, 0.5, 900, 8000, 1.0, 0.9)


def build_sfx(out):
    out.mkdir(parents=True, exist_ok=True); man = {}
    lib = {
        "whoosh": (lambda: whoosh(0.6, 0.58), "Cut or transition: airy resonant sweep that peaks on the cut"),
        "whoosh_soft": (lambda: whoosh(0.5, 0.55, 260, 3200, .7, .3), "Zoom in/out: gentler, darker sweep"),
        "swoosh": (swoosh, "Quick bright swish for fast cuts (viral-style)"),
        "swipe": (lambda: whoosh(0.38, 0.5, 600, 6000, 1.0, .7), "Fast swipe between two shots"),
        "ding": (ding, "Clean bell accent for a key number or CTA"),
        "hit": (impact, "Headline word lands: soft sub-boom"),
        "pop": (pop, "Caption pill / sticker pops in (bubble pop)"),
        "tick": (tick, "Small connector word or accent line"),
        "shimmer": (shimmer, "Neon card appears"),
        "riser": (riser, "Build-up before a reveal or the CTA; peaks at its end"),
    }
    for name, (fn, desc) in lib.items():
        y, pk = fn(); wavfile.write(out / f"{name}.wav", SR, (y * 32000).astype(np.int16))
        man[name] = {"peak": round(float(pk), 3), "duration": round(len(y) / SR, 3), "about": desc}
    (out / "manifest.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
    return man


# ---------------------------------------------------------------- music beds
NOTE = {n: 440 * 2 ** ((i - 9) / 12) for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name, octv): return NOTE[name] * 2 ** (octv - 4)


def saw_pad(freqs, d, cutoff=1800):
    n = int(SR * d); t = np.arange(n) / SR; y = np.zeros(n)
    for f in freqs:
        for det in (-0.004, 0.004):
            ph = (t * f * (1 + det)) % 1.0; y += (2 * ph - 1) * 0.12
    y = lp_sweep(y, cutoff, cutoff)
    a = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.4)
    return y * a


def kick(vol=1.0):
    n = int(SR * .32); t = np.arange(n) / SR
    f = 48 + 120 * np.exp(-t * 34); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 11)
    return y * vol


def hat(vol=.25, open_=False):
    n = int(SR * (.22 if open_ else .05)); y = hp(rng.standard_normal(n), 6500) * env_exp(n, 14 if open_ else 70)
    return y * vol


def clap(vol=.5):
    n = int(SR * .2); y = hp(lp_sweep(rng.standard_normal(n), 5000, 2500), 900) * env_exp(n, 22)
    return y * vol


def pluck(f, d=.4, vol=.3):
    n = int(SR * d); t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .4 * np.sin(4 * np.pi * f * t) + .15 * np.sin(6 * np.pi * f * t)) * env_exp(n, 9)
    return y * vol


def bass(f, d, vol=.55):
    n = int(SR * d); t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / .01) * np.minimum(1, (d - t) / .05)
    return y * vol


def put(buf, x, at):
    i = int(at * SR)
    if i < 0 or i >= len(buf): return
    j = min(len(buf), i + len(x)); buf[i:j] += x[:j - i]


MOODS = {
    # name: bpm, chord roots (minor/major triads as semitone offsets), feel
    "upbeat":    dict(bpm=112, prog=[("A", 3, "m"), ("F", 3, "M"), ("C", 3, "M"), ("G", 3, "M")], drums="four", arp=True,  cut=2600, about="Bright pop-house bed with a four-on-the-floor kick and plucks. Fits Zoomwave."),
    "luxury":    dict(bpm=92,  prog=[("D", 3, "m"), ("A#", 2, "M"), ("F", 3, "M"), ("C", 3, "M")], drums="soft", arp=False, cut=1500, about="Warm, slow, spacious pad with a soft kick. Fits Clean typo and high-end listings."),
    "cinematic": dict(bpm=76,  prog=[("E", 3, "m"), ("C", 3, "M"), ("G", 3, "M"), ("D", 3, "M")], drums="pulse", arp=False, cut=1200, about="Dark, slow build with a low pulse. Fits serious market-update or finance content."),
}


def triad(root, octv, q):
    r = NOTE[root] * 2 ** (octv - 4); third = 3 if q == "m" else 4
    return [r, r * 2 ** (third / 12), r * 2 ** (7 / 12)]


def build_music(out, dur):
    out.mkdir(parents=True, exist_ok=True)
    for mood, m in MOODS.items():
        buf = np.zeros(int(SR * (dur + 2))); beat = 60 / m["bpm"]; bar = beat * 4; bars = int(dur / bar) + 2
        for b in range(bars):
            root, o, q = m["prog"][b % 4]; ch = triad(root, o + 1, q); t0 = b * bar
            put(buf, saw_pad(ch, bar + .15, m["cut"]) * (.8 if mood != "cinematic" else 1.1), t0)
            put(buf, bass(NOTE[root] * 2 ** (o - 5), beat * 3.6), t0)
            if m["drums"] == "four":
                for k in range(4): put(buf, kick(.95), t0 + k * beat); put(buf, hat(.22, True), t0 + k * beat + beat / 2)
                for k in (1, 3): put(buf, clap(.35), t0 + k * beat)
                for k in range(8): put(buf, hat(.1), t0 + k * beat / 2 + beat / 4)
            elif m["drums"] == "soft":
                for k in (0, 2): put(buf, kick(.55), t0 + k * beat)
                for k in range(8): put(buf, hat(.07), t0 + k * beat / 2 + beat / 4)
            else:
                for k in range(4): put(buf, kick(.5 if k else .8), t0 + k * beat)
            if m["arp"]:
                seq = [ch[0], ch[1], ch[2], ch[1] * 2, ch[2], ch[1], ch[0] * 2, ch[1]]
                for k, f in enumerate(seq): put(buf, pluck(f * 2, .3, .22), t0 + k * beat / 2)
        y = buf[:int(SR * dur)]
        y = y * np.minimum(1, np.arange(len(y)) / SR / 0.6) * np.minimum(1, (len(y) - np.arange(len(y))) / SR / 1.5)
        y = np.tanh(y * 1.3); y = norm(y, 0.89)
        wavfile.write(out / f"{mood}.wav", SR, (y * 32000).astype(np.int16))
    (out / "manifest.json").write_text(json.dumps({k: {"bpm": v["bpm"], "about": v["about"]} for k, v in MOODS.items()}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("assets"); ap.add_argument("--duration", type=float, default=45)
    a = ap.parse_args(); root = pathlib.Path(a.assets)
    m = build_sfx(root / "sfx"); build_music(root / "music", a.duration)
    print("sfx:", ", ".join(m)); print("music:", ", ".join(MOODS))
