#!/usr/bin/env python3
"""Prepare the realtor's raw video for build_reel.py. Usage: prep_reel.py <project_folder> [--cutout-until SECONDS]

Writes <project>/work/: aroll_full.mp4 (1080x1920, 30 fps, speech kept), faces.json (face box every 0.25 s).
Reports what is still needed and cannot be done here without a decision:
  transcript.json  [{"text","start","end"}] word timestamps (Claude makes it with the transcription tool and saves it here)
  cutout_hook.webm only when a hook word should sit behind the speaker; --cutout-until N cuts the first N seconds and runs the
                   HyperFrames background removal (slow on CPU: about 2.5 minutes per second of video)
"""
import argparse, json, pathlib, subprocess, sys, shutil
MAX_RAW = 90.0   # seconds of raw video used at most: a reel is short, and reading, face finding and planning scale with length
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--cutout-until", type=float)
ap.add_argument("--start", type=float, default=0, help="first second of the raw video to use")
ap.add_argument("--keep-pauses", action="store_true", help="do not cut pauses (dead air)")
ap.add_argument("--max", type=float, default=MAX_RAW, help="longest stretch of raw video used, in seconds (keeps the whole job under about 5 minutes)"); a = ap.parse_args()
P = pathlib.Path(a.project); W = P / "work"; W.mkdir(exist_ok=True); import activity; activity.log(P, "Preparing your footage: cutting the part we use and finding your face", "reading")
vids = sorted((P / "uploads" / "video").glob("*")) if (P / "uploads/video").exists() else []
if not vids: sys.exit("no video in uploads/video")
src = vids[-1]; out = W / "aroll_full.mp4"
VF = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30"
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-g", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
def dead_air(src, start, span):
    """[(from, to)] stretches of the raw video that are NOT dead air: pauses longer than 0.4 s are cut down to about 0.14 s"""
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(start), "-t", str(span), "-i", str(src), "-vn", "-af", "silencedetect=noise=-32dB:d=0.4", "-f", "null", "-"], capture_output=True, text=True)
    sil = []; cur = None
    for ln in r.stderr.splitlines():
        if "silence_start:" in ln: cur = float(ln.split("silence_start:")[1].split()[0])
        elif "silence_end:" in ln and cur is not None: sil.append((cur, float(ln.split("silence_end:")[1].split()[0]))); cur = None
    if cur is not None: sil.append((cur, span))
    keep, pos = [], 0.0
    for s0, e0 in sil:
        if s0 - pos > 0.05: keep.append((pos, s0 + .07))
        pos = max(pos, e0 - .07)
    if span - pos > 0.05: keep.append((pos, span))
    return [(round(start + x, 3), round(start + y, 3)) for x, y in keep if y - x > .05]
if not out.exists():
    segs = []
    if not a.keep_pauses:       # dead air out: scan up to twice the wanted length, keep speech until `max` seconds are filled
        segs = dead_air(src, a.start, a.max * 2); left = a.max; cut = []
        for x, y in segs:
            if left <= 0: break
            y = min(y, x + left); cut.append((x, y)); left -= y - x
        segs = cut
    if len(segs) > 1:
        fg = ";".join(f"[0:v]trim=start={x}:end={y},setpts=PTS-STARTPTS,{VF}[v{i}];[0:a]atrim=start={x}:end={y},asetpts=PTS-STARTPTS[a{i}]" for i, (x, y) in enumerate(segs))
        fg += ";" + "".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[v][a]"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", fg, "-map", "[v]", "-map", "[a]"] + ENC + [str(out)]
        (W / "deadair.json").write_text(json.dumps({"kept": segs, "kept_seconds": round(sum(y - x for x, y in segs), 1)}))
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(a.start), "-t", str(a.max), "-i", str(src), "-vf", VF] + ENC + [str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit("ffmpeg failed: " + r.stderr[-400:])
print("aroll_full.mp4 ready"); activity.log(P, "Footage is ready to edit", "reading")
if not (W / "faces.json").exists():
    fm = pathlib.Path(__file__).with_name("facemap.py")
    r = subprocess.run([sys.executable, str(fm), str(out), str(W / "faces.json")], capture_output=True, text=True)
    print("faces.json:", r.stdout.strip()[:120] or r.stderr[-300:])
need = []
if not (W / "transcript.json").exists(): need.append("work/transcript.json (word timestamps)")
if a.cutout_until and not (W / "cutout_hook.webm").exists():
    hook = W / "hook_src.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-t", str(a.cutout_until), "-c", "copy", str(hook)])
    cli = pathlib.Path.home() / ".claude/skills/hyperframes/scripts/plugin-cli.mjs"
    r = subprocess.run(["node", str(cli), "remove-background", str(hook), "-o", str(W / "cutout_hook.webm")], capture_output=True, text=True)
    print("cutout:", "done" if (W / "cutout_hook.webm").exists() else "FAILED " + (r.stderr or r.stdout)[-300:])
if need: print("STILL NEEDED:", "; ".join(need))
