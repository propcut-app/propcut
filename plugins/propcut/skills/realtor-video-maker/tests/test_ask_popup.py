"""Tests for the popup questions: ask_user.py -> GET /ask -> POST /answer -> wait_for.py answer, and the install button (/deps)."""
import http.client, json, pathlib, subprocess, sys, tempfile, threading, time, unittest
from http.server import ThreadingHTTPServer
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(HERE))
import intake_server, install_deps  # noqa: E402


class Popup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.proj = pathlib.Path(cls.tmp.name)
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), intake_server.make_handler(cls.proj)); cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json"}); r = c.getresponse(); d = json.loads(r.read()); c.close(); return r.status, d

    def ask(self, qid="q1"):
        subprocess.run([sys.executable, str(HERE / "ask_user.py"), str(self.proj), "--title", "Install?", "--text", "About 100 MB.", "--id", qid], check=True, capture_output=True)

    def test_no_question_means_empty(self):
        (self.proj / "ask.json").unlink(missing_ok=True); self.assertEqual(self.call("GET", "/ask")[1], {})

    def test_question_is_shown_and_answered_once(self):
        self.ask("q1"); st, a = self.call("GET", "/ask"); self.assertEqual((st, a["id"], a["yes"], a["no"]), (200, "q1", "Yes", "Not now"))
        self.assertEqual(self.call("POST", "/answer", {"id": "q1", "choice": "maybe"})[0], 400)          # only yes or no
        self.assertEqual(self.call("POST", "/answer", {"id": "other", "choice": "yes"})[0], 400)         # only the open question
        self.assertEqual(self.call("POST", "/answer", {"id": "q1", "choice": "yes"})[0], 200)
        self.assertEqual(json.loads((self.proj / "answer.json").read_text())["choice"], "yes")

    def test_new_question_clears_the_old_answer(self):
        self.ask("q2"); self.call("POST", "/answer", {"id": "q2", "choice": "no"}); self.ask("q3")
        self.assertFalse((self.proj / "answer.json").exists())

    def test_wait_for_answer_wakes_with_the_choice(self):
        self.ask("q4")
        pr = subprocess.Popen([sys.executable, str(HERE / "wait_for.py"), str(self.proj), "answer", "--timeout", "30"], stdout=subprocess.PIPE, text=True)
        try:
            time.sleep(2.5); self.assertIsNone(pr.poll())                       # still waiting
            self.call("POST", "/answer", {"id": "q4", "choice": "no"}); out, _ = pr.communicate(timeout=15)
            self.assertIn("choice=no", out)
        finally:
            if pr.poll() is None: pr.kill()

    def test_foreign_pages_cannot_answer(self):
        self.ask("q5"); c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request("POST", "/answer", json.dumps({"id": "q5", "choice": "yes"}), {"Content-Type": "application/json", "Origin": "http://evil.example"}); self.assertEqual(c.getresponse().status, 403); c.close()

    def test_deps_button_installs_known_packages_only(self):
        calls = []
        with mock.patch.object(install_deps, "missing", return_value=["scipy"]), mock.patch.object(install_deps, "install", side_effect=lambda n=None, **k: calls.append(n) or 0):
            self.assertEqual(self.call("GET", "/deps")[1]["missing"], ["scipy"])
            self.call("POST", "/deps/install")
            for _ in range(40):
                if intake_server.DEPS_STATE["state"] != "running": break
                time.sleep(0.1)
        self.assertEqual(calls, [["scipy"]])
        intake_server.DEPS_STATE.update(state="idle", note="")


if __name__ == "__main__":
    unittest.main()
