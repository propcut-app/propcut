"""Tests for the live activity feed: activity.py writes lines, GET /activity serves them, scripts and server events add to it."""
import http.client, json, pathlib, subprocess, sys, tempfile, threading, unittest
from http.server import ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(HERE))
import activity, intake_server  # noqa: E402


class Feed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = pathlib.Path(self.tmp.name)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), intake_server.make_handler(self.p)); self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self): self.srv.shutdown(); self.srv.server_close(); self.tmp.cleanup()

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5); c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json"})
        r = c.getresponse(); d = json.loads(r.read()); c.close(); return r.status, d

    def test_empty_then_lines_in_order_and_since(self):
        self.assertEqual(self.call("GET", "/activity")[1], {"items": [], "next": 0})
        activity.log(self.p, "First", "reading"); activity.log(self.p, "Second", "planning")
        d = self.call("GET", "/activity")[1]; self.assertEqual([i["text"] for i in d["items"]], ["First", "Second"]); self.assertEqual(d["next"], 2)
        activity.log(self.p, "Third"); d = self.call("GET", "/activity?since=2")[1]; self.assertEqual([i["text"] for i in d["items"]], ["Third"])

    def test_same_line_twice_in_a_row_is_added_once_and_log_never_raises(self):
        activity.log(self.p, "Same"); activity.log(self.p, "Same"); self.assertEqual(self.call("GET", "/activity")[1]["next"], 1)
        activity.log("/no/such/folder\0bad", "x"); activity.log(self.p, "")           # must not raise

    def test_progress_and_post_result_scripts_feed_it(self):
        subprocess.run([sys.executable, str(HERE / "progress.py"), str(self.p), "reading", "--note", "Transcribing 2 min of speech"], check=True, capture_output=True)
        subprocess.run([sys.executable, str(HERE / "post_result.py"), str(self.p), "draft", "--note", "Your draft is ready"], check=True, capture_output=True)
        texts = [i["text"] for i in self.call("GET", "/activity")[1]["items"]]
        self.assertIn("Transcribing 2 min of speech", texts); self.assertIn("Your draft is ready", texts)

    def test_realtor_actions_are_logged(self):
        self.call("POST", "/feedback", {"action": "render", "note": ""})
        self.assertIn("You pressed Render final video", [i["text"] for i in self.call("GET", "/activity")[1]["items"]])

    def test_old_lines_are_trimmed(self):
        for n in range(activity.KEEP + 130): activity.log(self.p, f"line {n}")
        self.assertLess(len((self.p / "activity.jsonl").read_text().splitlines()), activity.KEEP + 130)


if __name__ == "__main__":
    unittest.main()
