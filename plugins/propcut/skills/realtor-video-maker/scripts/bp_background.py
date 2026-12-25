"""Behind the Person: make work/aroll_bg.mp4, the camera clip with the speaker painted out (flat background colour, softly blended), so only ONE sharp
copy of the person (the cutout on top) is ever visible. Two sharp copies drift apart on zoom and show as a ghost outline.
Usage: bp_background.py <work_folder>   (about one minute for a 70 s clip)"""
import subprocess, sys, pathlib
import numpy as np
W = pathlib.Path(sys.argv[1]); a = W / "aroll_full.mp4"; c = W / "cutout_hook.webm"; out = W / "aroll_bg.mp4"
if not (a.exists() and c.exists()): sys.exit("need aroll_full.mp4 and cutout_hook.webm")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(a), "-frames:v", "1", "-vf", "crop=120:120:0:0,scale=1:1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
col = "0x%02x%02x%02x" % tuple(np.frombuffer(raw, dtype=np.uint8)[:3])           # the colour of the top-left corner stands for the background
D = "dilation=threshold0=255:threshold1=255:threshold2=255:threshold3=255"
fg = ("[1:v]alphaextract,format=gray," + ",".join([D] * 4) + ",gblur=sigma=5,negate,format=gbrp,split=2[m1][m2];"             # white = background, black = person (grown a little)
      "color=c=%s:s=1080x1920,format=gbrp[flat];[0:v]format=gbrp,split=2[s1][s2];[flat][s1][m1]maskedmerge,gblur=sigma=18[fill];"
      "[fill][s2][m2]maskedmerge,format=yuv420p[v]" % col)
r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(a), "-c:v", "libvpx-vp9", "-i", str(c), "-filter_complex", fg, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-c:a", "copy", "-shortest", str(out)], capture_output=True, text=True)
print("aroll_bg.mp4:", "done" if out.exists() and not r.returncode else "FAILED " + r.stderr[-300:])

# the raw cutout is a huge file that browsers often fail to seek (the speaker then vanishes in some scenes): re-encode it with a keyframe every 8 frames
orig = W / "cutout_hook.orig.webm"
if out.exists() and not orig.exists():
    c.rename(orig)
    r2 = subprocess.run(["ffmpeg", "-y", "-v", "error", "-c:v", "libvpx-vp9", "-i", str(orig), "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "0", "-crf", "32", "-g", "8", "-row-mt", "1", "-deadline", "realtime", "-cpu-used", "8", "-an", str(c)], capture_output=True, text=True)
    if r2.returncode or not c.exists(): orig.rename(c); print("cutout re-encode FAILED", r2.stderr[-200:])
    else: print("cutout_hook.webm re-encoded for reliable seeking")
