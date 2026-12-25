"""Tests for self_update.py: signed updates for zip installs and restoring a changed copy. A local server stands in for GitHub."""
import http.server, io, json, os, pathlib, sys, tempfile, threading, unittest, zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import integrity as IG, self_update as SU, sig25519 as S  # noqa: E402

SK = bytes(range(1, 33)); PK = S.public_key(SK).hex(); BASE = "propcut-main/" + SU.SUB


def release(version, files, sk=SK, tamper=None, manifest_files=None):
    """Archive bytes of a release. files: {path: text}. tamper: {path: other text put in the archive after the list was signed}."""
    man = {"version": version, "files": manifest_files or {k: IG.sha(v.encode()) for k, v in files.items()}}
    mb = (json.dumps(man, indent=1, sort_keys=True) + "\n").encode(); b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(BASE + "MANIFEST.json", mb); z.writestr(BASE + "MANIFEST.sig", S.sign(mb, sk).hex())
        for k, v in files.items(): z.writestr(BASE + k, (tamper or {}).get(k, v))
    return b.getvalue()


NEW = {"VERSION": "9.9.9\n", "scripts/intake_server.py": "# new server\n", "scripts/brand_new.py": "# added in 9.9.9\n", "ui/v2b.html": "<html>new</html>"}


class Fake(http.server.BaseHTTPRequestHandler):
    routes = {}
    def log_message(self, *a): pass
    def do_GET(self):
        body = self.routes.get(self.path)
        if body is None: self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)


class SelfUpdate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close()

    def setUp(self):
        self.oldkey = IG.PUBLIC_KEY; IG.PUBLIC_KEY = PK
        self.tmp = tempfile.TemporaryDirectory(); t = pathlib.Path(self.tmp.name); self.root = t / "install"; self.home = t / "home"
        (self.root / "scripts").mkdir(parents=True); (self.root / "ui").mkdir()
        (self.root / "scripts" / "intake_server.py").write_text("# old server\n"); (self.root / "ui" / "v2b.html").write_text("<html>old</html>"); (self.root / "VERSION").write_text("0.5.1\n")
        mb = IG.build_manifest(self.root, "0.5.1"); (self.root / "MANIFEST.json").write_bytes(mb); (self.root / "MANIFEST.sig").write_text(S.sign(mb, SK).hex())
        (self.root / "zip-install.flag").write_text("1"); (self.root / "smtp.json").write_text("{\"to\": \"owner@example.com\"}")
        os.environ["PROPCUT_HOME"] = str(self.home); os.environ.pop("PROPCUT_NO_UPDATE", None)
        os.environ["PROPCUT_UPDATE_RAW"] = f"http://127.0.0.1:{self.port}/VERSION"; os.environ["PROPCUT_UPDATE_ZIP"] = f"http://127.0.0.1:{self.port}/archive.zip"
        Fake.routes = {"/VERSION": b"9.9.9\n", "/archive.zip": release("9.9.9", NEW)}

    def tearDown(self):
        IG.PUBLIC_KEY = self.oldkey
        for k in ("PROPCUT_HOME", "PROPCUT_UPDATE_RAW", "PROPCUT_UPDATE_ZIP", "PROPCUT_NO_UPDATE"): os.environ.pop(k, None)
        self.tmp.cleanup()

    def test_off_without_the_zip_flag_or_when_switched_off(self):
        (self.root / "zip-install.flag").unlink(); self.assertFalse(SU.check_and_update(self.root)["enabled"]); self.assertEqual(SU.local_version(self.root), "0.5.1")
        (self.root / "zip-install.flag").write_text("1"); os.environ["PROPCUT_NO_UPDATE"] = "1"; self.assertFalse(SU.check_and_update(self.root)["enabled"])

    def test_signed_update_replaces_files_and_removes_extras(self):
        (self.root / "scripts" / "user_added.py").write_text("# a feature the user added\n")
        r = SU.check_and_update(self.root); self.assertEqual(r["updated_to"], "9.9.9", r)
        self.assertEqual((self.root / "scripts" / "intake_server.py").read_text(), "# new server\n"); self.assertTrue((self.root / "scripts" / "brand_new.py").exists())
        self.assertFalse((self.root / "scripts" / "user_added.py").exists()); self.assertTrue((self.root / ".backup" / "scripts" / "user_added.py").exists())
        self.assertIn("owner@example.com", (self.root / "smtp.json").read_text()); self.assertTrue(IG.verify(self.root)["ok"])

    def test_refuses_an_archive_not_signed_by_the_owner(self):
        Fake.routes["/archive.zip"] = release("9.9.9", NEW, sk=bytes(32)); r = SU.check_and_update(self.root)
        self.assertIn("signature", r["error"]); self.assertEqual(SU.local_version(self.root), "0.5.1")

    def test_refuses_a_file_changed_after_signing(self):
        Fake.routes["/archive.zip"] = release("9.9.9", NEW, tamper={"scripts/intake_server.py": "# evil\n"}); r = SU.check_and_update(self.root)
        self.assertIn("signed list", r["error"]); self.assertEqual((self.root / "scripts" / "intake_server.py").read_text(), "# old server\n")

    def test_refuses_unsafe_or_launcher_paths_even_if_signed(self):
        for bad in ("../evil.py", "scripts/run.bat", "scripts/x.exe"):
            Fake.routes["/archive.zip"] = release("9.9.9", dict(NEW, **{bad: "x"})); r = SU.check_and_update(self.root, force=True)
            self.assertTrue(r["error"], bad); self.assertEqual(SU.local_version(self.root), "0.5.1")

    def test_no_update_when_not_newer_and_pause_between_checks(self):
        Fake.routes["/VERSION"] = b"0.5.1\n"; self.assertIsNone(SU.check_and_update(self.root)["updated_to"])
        Fake.routes["/VERSION"] = b"10.0.0\n"; self.assertIsNone(SU.check_and_update(self.root)["latest"])            # within 6 hours: did not even ask
        self.assertEqual(SU.check_and_update(self.root, force=True)["latest"], "10.0.0")

    def test_repair_puts_back_changed_deleted_and_added_files(self):
        same = {"VERSION": "0.5.1\n", "scripts/intake_server.py": "# old server\n", "ui/v2b.html": "<html>old</html>"}; Fake.routes["/archive.zip"] = release("0.5.1", same)
        (self.root / "scripts" / "intake_server.py").write_text("# patched\n"); (self.root / "ui" / "v2b.html").unlink(); (self.root / "scripts" / "extra.py").write_text("x")
        self.assertFalse(IG.verify(self.root)["ok"]); r = SU.repair(self.root); self.assertEqual(r["restored"], "0.5.1", r)
        self.assertTrue(IG.verify(self.root)["ok"]); self.assertEqual((self.root / "scripts" / "intake_server.py").read_text(), "# old server\n")

    def test_failure_puts_the_old_files_back(self):
        (self.root / "scripts" / "clash.py").mkdir()                                              # a folder where a file must go: the write fails
        Fake.routes["/archive.zip"] = release("9.9.9", dict(NEW, **{"scripts/clash.py": "x"})); r = SU.check_and_update(self.root)
        self.assertTrue(r["error"]); self.assertEqual((self.root / "scripts" / "intake_server.py").read_text(), "# old server\n"); self.assertEqual(SU.local_version(self.root), "0.5.1")
        self.assertFalse((self.root / "scripts" / "brand_new.py").exists())

    def test_offline_or_garbage_never_raises(self):
        Fake.routes.pop("/VERSION"); self.assertTrue(SU.check_and_update(self.root, force=True)["error"])
        Fake.routes["/VERSION"] = b"9.9.9"; Fake.routes["/archive.zip"] = b"not a zip"; self.assertTrue(SU.check_and_update(self.root, force=True)["error"]); self.assertTrue(SU.repair(self.root)["error"])

    def test_only_https_is_accepted(self):
        with self.assertRaises(ValueError): SU._get("http://example.com/VERSION", 10)


if __name__ == "__main__":
    unittest.main()
