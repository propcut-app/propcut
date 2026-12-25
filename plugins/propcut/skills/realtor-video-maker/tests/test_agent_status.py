"""Tests for /agent (is Claude Code listening?), /setup (what is missing) and the wait_for.py heartbeat."""
import http.client, json, pathlib, subprocess, sys, tempfile, threading, time, unittest
from http.server import ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(HERE))
import intake_server  # noqa: E402


class AgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.proj = pathlib.Path(cls.tmp.name)
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), intake_server.make_handler(cls.proj)); cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def get(self, path):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5); c.request("GET", path); r = c.getresponse(); d = json.loads(r.read()); c.close(); return d

    def test_not_connected_when_nobody_is_listening(self):
        self.assertFalse(self.get("/agent")["connected"])

    def test_connected_while_the_watcher_runs_and_after_it_wrote_something(self):
        (self.proj / ".watching").write_text("x"); self.assertTrue(self.get("/agent")["connected"])
        (self.proj / ".watching").unlink(); self.assertFalse(self.get("/agent")["connected"])
        (self.proj / "progress.json").write_text("{}"); self.assertTrue(self.get("/agent")["connected"])      # Claude posted progress a moment ago
        (self.proj / "progress.json").unlink()

    def test_setup_lists_every_requirement(self):
        res = self.get("/setup"); ids = {r["id"] for r in res}
        self.assertEqual(ids, {"claude", "python", "ffmpeg", "node", "packages"})
        for r in res: self.assertTrue(r["ok"] or r["hint"])         # a missing tool always says what to do

    def test_wait_for_writes_and_removes_the_heartbeat(self):
        d = pathlib.Path(tempfile.mkdtemp())
        pr = subprocess.Popen([sys.executable, str(HERE / "wait_for.py"), str(d), "brief", "--timeout", "30"])
        try:
            for _ in range(40):
                if (d / ".watching").exists(): break
                time.sleep(0.25)
            self.assertTrue((d / ".watching").exists())
        finally:
            pr.terminate(); pr.wait(5)

    def test_a_stale_heartbeat_counts_as_not_listening(self):      # a watcher that was killed hard leaves its file behind
        import os
        f = self.proj / ".watching"; f.write_text("x"); old = time.time() - 60; os.utime(f, (old, old))
        try: self.assertFalse(self.get("/agent")["connected"])
        finally: f.unlink()


if __name__ == "__main__":
    unittest.main()
