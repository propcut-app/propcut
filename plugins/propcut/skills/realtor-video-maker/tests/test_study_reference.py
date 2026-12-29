import http.server, json, pathlib, subprocess, sys, tempfile, threading, unittest
SK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SK / "scripts"))
import study_reference as sr


class T(unittest.TestCase):
    def test_finds_video_in_page_text(self):
        page = '<meta property="og:title" content="Nice reel"><x>"url":"https:\\/\\/v1.pinimg.com\\/videos\\/iht\\/expMp4\\/aa\\/bb_720w.mp4"</x>'
        mp4, cap, title = sr.find_video(page)
        self.assertEqual(mp4, "https://v1.pinimg.com/videos/iht/expMp4/aa/bb_720w.mp4")
        self.assertEqual(title, "Nice reel")

    def test_page_without_video_is_reported_not_crashed(self):
        d = pathlib.Path(tempfile.mkdtemp()); (d / "p.html").write_text("<title>only a picture</title>")
        h = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(d), **k)
        srv = http.server.HTTPServer(("127.0.0.1", 0), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
        proj = tempfile.mkdtemp()
        r = subprocess.run([sys.executable, str(SK / "scripts" / "study_reference.py"), proj, f"http://127.0.0.1:{srv.server_port}/p.html"], capture_output=True, text=True, encoding="utf-8")
        srv.shutdown()
        out = json.loads(r.stdout)
        self.assertFalse(out["ok"]); self.assertIn("no video", out["reason"])


if __name__ == "__main__":
    unittest.main()
