"""Tests for the realtor's own library of reference links and styles (~/.propcut/library.json)."""
import http.client, importlib, json, os, pathlib, subprocess, sys, tempfile, threading, unittest
from http.server import ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(HERE))
import library, intake_server  # noqa: E402


class Lib(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.home = pathlib.Path(self.tmp.name) / "home"; self.p = pathlib.Path(self.tmp.name) / "project"; self.p.mkdir()
        self.old = os.environ.get("PROPCUT_HOME"); os.environ["PROPCUT_HOME"] = str(self.home); importlib.reload(library)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), intake_server.make_handler(self.p)); self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close()
        if self.old is None: os.environ.pop("PROPCUT_HOME", None)
        else: os.environ["PROPCUT_HOME"] = self.old
        importlib.reload(library); self.tmp.cleanup()

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5); c.request(method, path, json.dumps(body) if body is not None else None, {"Content-Type": "application/json"})
        r = c.getresponse(); d = json.loads(r.read()); c.close(); return r.status, d

    def test_same_video_is_one_entry_even_with_tracking_parameters(self):
        library.upsert("reference", "https://www.pinterest.com/pin/1/?invite_code=abc&sender=9")
        library.upsert("reference", "https://www.pinterest.com/pin/1/")
        self.assertEqual(len(library.items()), 1)

    def test_empty_fields_never_erase_what_is_saved(self):
        library.upsert("reference", "https://x.com/v/1", style="lemo:dark-keynote", accent="#FF7A1A", note="no custom icons", status="cloned")
        e = library.upsert("reference", "https://x.com/v/1")
        self.assertEqual((e["style"], e["accent"], e["note"], e["status"]), ("lemo:dark-keynote", "#FF7A1A", "no custom icons", "cloned"))

    def test_links_that_are_not_web_links_are_refused(self):
        with self.assertRaises(ValueError): library.upsert("reference", "file:///C:/secret.txt")
        with self.assertRaises(ValueError): library.upsert("reference", "javascript:alert(1)")

    def test_attaching_a_link_in_the_page_saves_it_and_the_library_is_served(self):
        self.call("POST", "/references", {"links": [{"url": "https://pin.it/abc", "clone": True}]})
        items = self.call("GET", "/library")[1]["items"]
        self.assertEqual([i["url"] for i in items], ["https://pin.it/abc"])
        self.assertTrue((self.home / "library.json").is_file()); self.assertFalse((self.p / "library.json").exists())      # never inside a project

    def test_reference_status_writes_what_was_learned(self):
        self.call("POST", "/references", {"links": [{"url": "https://pin.it/abc"}]})
        subprocess.run([sys.executable, str(HERE / "reference_status.py"), str(self.p), "https://pin.it/abc", "--status", "cloned", "--style", "lemo:dark-keynote", "--accent", "#FF7A1A", "--note", "icons differ"],
                       check=True, capture_output=True, env=dict(os.environ, PROPCUT_HOME=str(self.home)))
        e = self.call("GET", "/library")[1]["items"][0]; self.assertEqual((e["status"], e["style"], e["note"]), ("cloned", "lemo:dark-keynote", "icons differ"))

    def test_a_style_can_be_saved_and_a_entry_removed(self):
        d = self.call("POST", "/library", {"action": "add", "kind": "style", "title": "My orange keynote", "style": "lemo:dark-keynote", "accent": "#FF7A1A"})[1]
        self.assertEqual(d["items"][0]["kind"], "style")
        self.assertEqual(self.call("POST", "/library", {"action": "remove", "id": d["items"][0]["id"]})[1]["items"], [])
        self.assertEqual(self.call("POST", "/library", {"action": "add", "kind": "reference", "url": "nope"})[0], 400)

    def test_library_is_not_part_of_the_shipped_package(self):
        root = HERE.parent
        self.assertEqual([str(f) for f in root.rglob("library.json")], [])


if __name__ == "__main__":
    unittest.main()
