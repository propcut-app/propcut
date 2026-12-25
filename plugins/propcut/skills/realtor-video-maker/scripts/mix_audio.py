#!/usr/bin/env python3
"""Mix the music bed + sound effects for a project into <project>/assets/bed.wav.

Usage: mix_audio.py <project_dir> [--voice assets/aroll_full.mp4] [--sound sound.json] [--dur 40.75]

Reads  <project>/sound.json        realtor settings (falls back to scripts/sound.default.json)
       <project>/sfx_events.json   what happens when, written by the builder: [{"t":3.9,"cat":"transition"}, ...]
       <project>/assets/sfx, assets/music   from make_sound_assets.py (created on demand)
Writes <project>/assets/bed.wav    music (ducked under the voice) + effects; the composition plays it as an <audio>.
The voice itself stays on the A-roll <video>, untouched, so editing the mix never degrades speech.
"""
import argparse, json, pathlib, subprocess, sys
import numpy as np
from scipy.io import wavfile

SR = 44100
HERE = pathlib.Path(__file__).parent


def load_audio(path, dur=None):
    """decode anything ffmpeg understands to mono float32 at 44.1 kHz"""
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)] + (["-t", str(dur)] if dur else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32).copy()


def moving_mean(x, k):
    """same result as np.convolve(x, ones(k)/k, "same") in linear time (the direct convolution took minutes on a 90 s video)"""
    c = np.concatenate([[0.0], np.cumsum(x, dtype=np.float64)]); n = len(x); lo = np.arange(n) - (k - 1) // 2 - (1 if k % 2 == 0 else 0) + (1 if k % 2 == 0 else 0)
    i0 = np.clip(np.arange(n) - k // 2, 0, n); i1 = np.clip(np.arange(n) - k // 2 + k, 0, n)
    return (c[i1] - c[i0]) / k


def smooth_env(x, win):
    k = max(1, int(win * SR)); c = np.cumsum(np.insert(np.abs(x), 0, 0))
    e = (c[k:] - c[:-k]) / k
    return np.pad(e, (k // 2, len(x) - len(e) - k // 2), mode="edge")[:len(x)]


def duck_curve(voice, d):
    """1.0 = music untouched, (1-amount) = music pulled down while someone speaks"""
    env = smooth_env(voice, 0.05) > d["threshold"]
    g = np.where(env, 1 - d["amount"], 1.0).astype(np.float64)
    out = np.empty_like(g); s = 1.0; blk = int(SR * 0.01)   # 10 ms blocks
    for i in range(0, len(g), blk):
        tgt = g[i:i + blk].mean()
        tau = d["attack"] if tgt < s else d["release"]       # fall fast, recover slowly
        s += (tgt - s) * (1 - np.exp(-0.01 / tau)); out[i:i + blk] = s
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("project")
    ap.add_argument("--voice", default="assets/aroll_full.mp4"); ap.add_argument("--sound", default="sound.json")
    ap.add_argument("--dur", type=float, default=None)
    a = ap.parse_args(); P = pathlib.Path(a.project); import activity; activity.log(P, "Mixing the music and sound effects", "building")
    sp = P / a.sound
    S = json.loads((sp if sp.exists() else HERE / "sound.default.json").read_text(encoding="utf-8"))
    ev = json.loads((P / "sfx_events.json").read_text(encoding="utf-8")) if (P / "sfx_events.json").exists() else []
    voice_path = P / a.voice
    voice = load_audio(voice_path) if voice_path.exists() else np.zeros(1, np.float32)
    dur = a.dur or max(len(voice) / SR, (max([e["t"] for e in ev]) + 2) if ev else 10)
    N = int(dur * SR); music_buf = np.zeros(N); sfx_buf = np.zeros(N)
    # Reference level = how loud the realtor speaks (mean power of the 100 ms windows that contain speech).
    # Music and effects are set relative to it, so they can never end up louder than the voice.
    vw = [voice[i:i + SR // 10] for i in range(0, max(1, len(voice) - SR // 10), SR // 10)]
    vr = [float(np.mean(w ** 2)) for w in vw if np.sqrt(np.mean(w ** 2)) > 0.02]
    voice_db = 10 * np.log10(np.mean(vr)) if vr else -20.0
    rms_of = lambda x: float(np.sqrt(np.mean(x[np.abs(x) > np.abs(x).max() * .03] ** 2)) + 1e-9)
    assets = P / "assets"
    if not (assets / "sfx" / "manifest.json").exists():
        subprocess.run([sys.executable, str(HERE / "make_sound_assets.py"), str(assets), "--duration", str(int(dur) + 2)], check=True)
    man = json.loads((assets / "sfx" / "manifest.json").read_text(encoding="utf-8"))

    # ---- music
    m = S["music"]; report = []
    if m["enabled"]:
        mp = pathlib.Path(m["file"]) if m.get("file") else assets / "music" / f'{m["mood"]}.wav'
        if not mp.exists(): sys.exit(f"music file not found: {mp}")
        mus = load_audio(mp); st = int(m.get("start", 0) * SR)
        if len(mus) < N + st: mus = np.tile(mus, int((N + st) / len(mus)) + 1)
        mus = mus[st:st + N].astype(np.float64)
        fi, fo = int(m["fade_in"] * SR), int(m["fade_out"] * SR)
        if fi: mus[:fi] *= np.linspace(0, 1, fi)
        if fo: mus[-fo:] *= np.linspace(1, 0, fo)
        if m["duck"]["enabled"] and len(voice) > 1:
            v = np.pad(voice, (0, max(0, N - len(voice))))[:N]; mus *= duck_curve(v, m["duck"])
        mus = mus / rms_of(mus) * 10 ** ((voice_db - 8) / 20)      # volume 1.0 = music 8 dB under the voice
        music_buf += mus * m["volume"]; report.append(f'music {mp.stem} vol {m["volume"]}' + (" ducked" if m["duck"]["enabled"] else ""))

    # ---- sfx
    n_ev = 0
    if S["sfx"]["enabled"]:
        cache = {}
        for e in ev:
            cat = e["cat"]; c = S["sfx"]["categories"].get(cat)
            if not c or not c["enabled"]: continue
            o = S.get("overrides", {}).get(f'{cat}@{e["t"]}', {})
            if o.get("mute"): continue
            name = o.get("sound", c["sound"]); vol = o.get("volume", c["volume"]) * S["sfx"]["master"]
            vol *= 10 ** (-S["sfx"].get("below_voice_db", 6) / 20)
            if name not in man: sys.exit(f"unknown sound '{name}'. Available: {', '.join(man)}")
            if name not in cache:
                w = load_audio(assets / "sfx" / f"{name}.wav"); cache[name] = w / rms_of(w) * 10 ** (voice_db / 20)   # every effect starts at speech level, then is scaled down
            x = cache[name]; at = int((e["t"] + o.get("offset", 0) - man[name]["peak"]) * SR)
            lo, hi = max(0, at), min(N, at + len(x))
            if hi > lo: sfx_buf[lo:hi] += x[lo - at:hi - at] * vol; n_ev += 1
        # safety: the loudest 400 ms of effects must stay at least 3 dB under the speech level
        k = SR * 4 // 10; sm = np.sqrt(np.maximum(moving_mean(sfx_buf ** 2, k), 0)); top = 20 * np.log10(sm.max() + 1e-9)
        cap = voice_db - 3
        if top > cap: sfx_buf *= 10 ** ((cap - top) / 20); report.append(f"effects trimmed {top - cap:.1f} dB to stay under the voice")
        report.append(f"{n_ev} sound effects")
    mix = music_buf + sfx_buf

    ceil = 10 ** (S.get("loudness", {}).get("peak_ceiling_db", -1.0) / 20); pk = np.max(np.abs(mix)) + 1e-9
    if pk > ceil: mix *= ceil / pk
    wavfile.write(assets / "bed.wav", SR, (mix * 32767).astype(np.int16))
    def r(x): return 10 * np.log10(np.mean(x[np.abs(x) > 1e-4] ** 2) + 1e-12) if np.any(np.abs(x) > 1e-4) else -99
    print("wrote", assets / "bed.wav", "|", "; ".join(report), f"| {dur:.2f}s"); activity.log(P, "Sound is mixed", "building")
    print(f"levels: voice {voice_db:.1f} dB | music {r(music_buf):.1f} dB ({r(music_buf) - voice_db:+.1f} vs voice) | effects {r(sfx_buf):.1f} dB ({r(sfx_buf) - voice_db:+.1f} vs voice)")


if __name__ == "__main__":
    main()
