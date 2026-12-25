import json, pathlib, shutil, subprocess, sys, tempfile, unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import compress_video as cv


class TargetSize(unittest.TestCase):
    def test_4k_landscape_becomes_1080p(self): self.assertEqual(cv.target_size(3840, 2160), (1920, 1080))
    def test_4k_portrait_short_side_1080(self): self.assertEqual(cv.target_size(2160, 3840), (1080, 1920))
    def test_never_upscales(self): self.assertEqual(cv.target_size(1280, 720), (1280, 720))
    def test_even_sizes(self):
        w, h = cv.target_size(4000, 3000); self.assertEqual((w % 2, h % 2), (0, 0)); self.assertEqual(min(w, h), 1080)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg not installed")
class RealFile(unittest.TestCase):
    def test_big_file_shrinks_and_keeps_name(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); src = d / "uploads" / "video" / "clip.mp4"; src.parent.mkdir(parents=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=2560x1440:rate=25:duration=2", "-c:v", "libx264", "-b:v", "30M", "-pix_fmt", "yuv420p", str(src)], check=True)
            before = src.stat().st_size
            self.assertEqual(cv.compress(d, src), "done")
            p = cv.probe(src)
            self.assertEqual((p["w"], p["h"]), (1920, 1080)); self.assertLess(src.stat().st_size, before)
            st = json.loads((d / "compress.json").read_text()); self.assertEqual(st["state"], "done")
            self.assertEqual(list(src.parent.glob("*.compressing*")), [])

    def test_light_file_is_left_alone(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); src = d / "clip.mp4"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=25:duration=1", "-c:v", "libx264", "-b:v", "2M", "-pix_fmt", "yuv420p", str(src)], check=True)
            data = src.read_bytes()
            self.assertEqual(cv.compress(d, src), "skipped"); self.assertEqual(src.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
