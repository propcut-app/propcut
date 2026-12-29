"""Automatic mode with a FAKE Claude Code: nothing real is started, no network."""
import importlib, json, os, pathlib, sys, tempfile, time, unittest

HERE = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(HERE))


class Auto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); t = pathlib.Path(self.tmp.name)
        self.old = os.environ.get("PROPCUT_HOME"); os.environ["PROPCUT_HOME"] = str(t / "home")
        import autorun; self.A = importlib.reload(autorun); self.p = t / "project"; self.p.mkdir()
        # a fake "claude": records the phase and what it was told, then exits
        fake = t / "fake_claude.py"; fake.write_text("import sys,os\nd=sys.stdin.read()\nopen('ran.txt','w').write(d)\nopen('args.txt','w').write(' '.join(sys.argv[1:]))\n", encoding="utf-8")
        if os.name == "nt": self.exe = t / "claude.bat"; self.exe.write_text(f'@echo off\r\n"{sys.executable}" "{fake}" %*\r\n')
        else: self.exe = t / "claude"; self.exe.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n'); self.exe.chmod(0o755)
        self.A.find_claude = lambda: str(self.exe)

    def tearDown(self):
        if self.old is None: os.environ.pop("PROPCUT_HOME", None)
        else: os.environ["PROPCUT_HOME"] = self.old
        self.tmp.cleanup()

    def test_off_until_the_realtor_ticks(self):
        self.assertEqual(self.A.get(), {"enabled": False, "decided": False, "acked": False})
        with self.assertRaises(ValueError): self.A.set_enabled(True, False)
        self.assertFalse(self.A.get()["enabled"])
        self.assertEqual(self.A.set_enabled(True, True), {"enabled": True, "decided": True, "acked": True})
        self.assertEqual(self.A.set_enabled(False, False), {"enabled": False, "decided": True, "acked": False})

    def test_needs_claude_code_on_the_computer(self):
        self.A.find_claude = lambda: None
        with self.assertRaises(ValueError): self.A.set_enabled(True, True)

    def test_phases_follow_the_page(self):
        st = {}
        self.assertIsNone(self.A.next_phase(self.p, st))
        (self.p / "brief.json").write_text(json.dumps({"submitted_at": 100}))
        self.assertEqual(self.A.next_phase(self.p, st), ("plan", 100)); st["brief"] = 100
        self.assertIsNone(self.A.next_phase(self.p, st))
        (self.p / "storyboard.json").write_text(json.dumps({"state": "draft", "user_stamp": 5}))
        self.assertIsNone(self.A.next_phase(self.p, st))      # a draft is Claude's own: nothing to do
        (self.p / "storyboard.json").write_text(json.dumps({"state": "revised", "user_stamp": 6}))
        self.assertEqual(self.A.next_phase(self.p, st), ("revise", 6)); st["sb"] = 6
        (self.p / "storyboard.json").write_text(json.dumps({"state": "approved", "user_stamp": 7}))
        self.assertEqual(self.A.next_phase(self.p, st), ("build", 7)); st["sb"] = 7
        (self.p / "feedback.json").write_text(json.dumps({"stamp": 9, "action": "changes"}))
        self.assertEqual(self.A.next_phase(self.p, st), ("feedback", 9))

    def test_a_session_of_their_own_that_is_waiting_goes_first(self):
        (self.p / "brief.json").write_text(json.dumps({"submitted_at": 100}))
        (self.p / ".waiter-brief").write_text(str(time.time()))
        self.assertIsNone(self.A.next_phase(self.p, {}))      # nothing is done twice
        os.utime(self.p / ".waiter-brief", (time.time() - 60, time.time() - 60))
        self.assertEqual(self.A.next_phase(self.p, {}), ("plan", 100))

    def test_a_phase_runs_claude_in_the_project_with_limited_tools(self):
        (self.p / "brief.json").write_text(json.dumps({"submitted_at": 100}))
        self.assertTrue(self.A.run_phase(self.p, "plan"))
        told = (self.p / "ran.txt").read_text(encoding="utf-8"); args = (self.p / "args.txt").read_text(encoding="utf-8")
        self.assertIn("Phase PLAN", told); self.assertIn(str(self.p), told); self.assertIn("SKILL.md", told)
        self.assertIn("-p", args); self.assertIn("--allowedTools", args); self.assertNotIn("dangerously", args)
        self.assertIn("Bash(python:*)", args); self.assertNotIn("Bash(curl", args); self.assertNotIn("Bash(rm", args)

    def test_a_failed_run_is_said_in_plain_words(self):
        self.exe.write_text(("@echo off\r\nexit /b 3\r\n") if os.name == "nt" else "#!/bin/sh\nexit 3\n")
        self.assertFalse(self.A.run_phase(self.p, "plan"))
        self.assertTrue(any("stopped before it finished" in json.loads(l)["text"] for l in (self.p / "activity.jsonl").read_text(encoding="utf-8").splitlines()))

    def test_giving_up_stops_claude_and_writes_nothing_more(self):
        import threading
        fake = pathlib.Path(self.exe).parent / "fake_claude.py"
        fake.write_text("import sys,time\nsys.stdin.read()\ntime.sleep(60)\n")
        self.A.STATE.update(running=True)
        th = threading.Thread(target=lambda: (self.A.run_phase(self.p, "build"), self.A.STATE.update(running=False))); th.start()
        for _ in range(50):
            if self.A.CHILD.get("p") is not None: break
            time.sleep(0.1)
        t0 = time.time(); self.assertTrue(self.A.stop(wait=20)); th.join(5)
        self.assertLess(time.time() - t0, 15); self.assertFalse(th.is_alive())
        self.assertFalse((self.p / "activity.jsonl").exists())      # no "stopped before it finished" message after the realtor started over


if __name__ == "__main__": unittest.main()
