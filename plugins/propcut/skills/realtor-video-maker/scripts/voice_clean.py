#!/usr/bin/env python3
"""Voice processing (Phase 7 of references/pro-editor-spec.md). Usage: voice_clean.py <project> [--target -14] [--denoise auto|on|off] [--no-eq]

Processes the voice track of work/aroll_full.mp4 and keeps the video stream untouched (stream copy). The input is saved as aroll_full.pre_audio.mp4 first, and the raw upload is never changed.
Chain (light on purpose, so the voice stays natural):
  high-pass 80 Hz (rumble) -> noise reduction (only when edl.json says the footage is noisy, or --denoise on) -> gentle presence EQ (+1.5 dB at 3 kHz, -1 dB at 250 Hz)
  -> soft compression (2:1) -> loudness normalisation to --target LUFS (default -14, the social-media standard; the music bed sits about 19 dB under the voice)
Reports the loudness before and after."""
import argparse, json, pathlib, re, shutil, subprocess, sys
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--target", type=float, default=-14.0)
ap.add_argument("--denoise", default="auto", choices=["auto", "on", "off"]); ap.add_argument("--no-eq", action="store_true"); a = ap.parse_args()
W = pathlib.Path(a.project) / "work"; src = W / "aroll_full.mp4"
if not src.exists(): sys.exit("run analyze_speech.py or prep_reel.py first")
def lufs(f):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.search(r"Integrated loudness:\s+I:\s+(-?[\d.]+) LUFS.*?True peak:\s+Peak:\s+(-?[\d.]+) dBFS", r, re.S); return (float(m.group(1)), float(m.group(2))) if m else (None, None)
edl = json.loads((W / "edl.json").read_text(encoding="utf-8-sig")) if (W / "edl.json").exists() else {}
snr = (edl.get("audio") or {}).get("snr_db"); noisy = a.denoise == "on" or (a.denoise == "auto" and snr is not None and snr < 35)
before = lufs(src); chain = ["highpass=f=80"]
if noisy: chain.append("afftdn=nr=10:nf=-45")
if not a.no_eq: chain += ["equalizer=f=250:t=q:w=1:g=-1", "equalizer=f=3000:t=q:w=1:g=1.5"]
chain.append("acompressor=threshold=-20dB:ratio=2:attack=15:release=180:makeup=2")
# loudnorm in two passes for an exact target
pre = ",".join(chain)
r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(src), "-vn", "-af", pre + f",loudnorm=I={a.target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(r[r.rfind("{"):r.rfind("}") + 1])
ln = f"loudnorm=I={a.target}:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
shutil.copy(src, W / "aroll_full.pre_audio.mp4"); tmp = W / "aroll_full.audio.mp4"
r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(W / "aroll_full.pre_audio.mp4"), "-map", "0:v", "-map", "0:a", "-c:v", "copy", "-af", pre + "," + ln, "-c:a", "aac", "-b:a", "192k", str(tmp)], capture_output=True, text=True)
if r.returncode: sys.exit("ffmpeg failed: " + r.stderr[-400:])
tmp.replace(src); after = lufs(src)
print(f"voice: {before[0]} LUFS (peak {before[1]} dB) -> {after[0]} LUFS (peak {after[1]} dB) | noise reduction {'on' if noisy else 'off'} | EQ {'off' if a.no_eq else 'on'}")
