"""facemap.py <video> <out.json> [step=0.25]: the main face box every `step` seconds. Runs on all CPU cores (a 2-minute video takes about 10 s)."""
import cv2, json, sys, os
from multiprocessing import Pool

def work(a):
    src, times = a
    cap = cv2.VideoCapture(src); det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml"); out = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
        if not ok: out.append((t, None, False)); continue
        g = cv2.cvtColor(cv2.resize(fr, (540, 960)), cv2.COLOR_BGR2GRAY)
        f = det.detectMultiScale(g, 1.1, 5, minSize=(120, 120)); box = None
        if len(f): x, y, w, h = max(f, key=lambda r: r[2] * r[3]); box = [int(x * 2), int(y * 2), int(w * 2), int(h * 2)]
        out.append((t, box, True))
    return out

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]; step = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
    cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS); dur = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / fps; cap.release()
    times = [round(i * step, 2) for i in range(int(dur / step) + 1) if i * step < dur]; n = max(1, min(os.cpu_count() or 4, 12))
    chunks = [times[i::n] for i in range(n)]
    with Pool(n) as p: parts = p.map(work, [(src, c) for c in chunks if c])
    rows = sorted([r for part in parts for r in part]); res = []; last = None
    for t, box, ok in rows:
        if not ok: break
        if box: last = box
        res.append({"t": t, "box": last})
    json.dump(res, open(out, "w")); print(len(res), "samples; sample:", res[0], res[len(res) // 2], res[-1])
