"""Tests for the local server's Host and Origin guard (run: python -m unittest discover -s tests -v).
They use an empty body on POST /help, so nothing is ever written: a request that passes the guard stops at 413."""
import http.client, pathlib, sys, tempfile, threading, unittest
from http.server import ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import intake_server  # noqa: E402


class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), intake_server.make_handler(pathlib.Path(cls.tmp.name)))
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def req(self, method, path, host=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.putrequest(method, path, skip_host=True)
        c.putheader("Host", host if host is not None else f"127.0.0.1:{self.port}")
        for k, v in headers.items(): c.putheader(k.replace("_", "-"), v)
        if method in ("POST", "PUT"): c.putheader("Content-Length", "0")
        c.endheaders()
        r = c.getresponse(); r.read(); c.close()
        return r.status

    def test_friendly_name_is_accepted_and_lookalikes_are_not(self):
        self.assertEqual(self.req("GET", "/styles.json", host=f"propcut.localhost:{self.port}"), 200)
        self.assertEqual(self.req("GET", "/styles.json", host=f"propcut.localhost:{self.port}", Origin=f"http://propcut.localhost:{self.port}"), 200)
        for bad in (f"propcut.localhost.evil.com:{self.port}", f"evil.propcut.localhost:{self.port}", f"propcut.localhost:{self.port + 1}"):
            self.assertEqual(self.req("GET", "/styles.json", host=bad), 403, bad)
        self.assertEqual(self.req("GET", "/styles.json", host=f"propcut.localhost:{self.port}", Origin="http://propcut.localhost.evil.com"), 403)

    def test_own_page_is_served(self):
        self.assertEqual(self.req("GET", "/styles.json"), 200)

    def test_localhost_host_is_accepted(self):
        self.assertEqual(self.req("GET", "/styles.json", host=f"localhost:{self.port}"), 200)

    def test_foreign_host_is_refused(self):          # DNS rebinding
        self.assertEqual(self.req("GET", "/styles.json", host="evil.example"), 403)
        self.assertEqual(self.req("GET", "/styles.json", host=f"evil.example:{self.port}"), 403)

    def test_wrong_port_in_host_is_refused(self):
        self.assertEqual(self.req("GET", "/styles.json", host="127.0.0.1:1"), 403)

    def test_cross_origin_post_is_refused(self):
        self.assertEqual(self.req("POST", "/help", Origin="http://evil.example"), 403)

    def test_null_origin_is_refused(self):
        self.assertEqual(self.req("POST", "/help", Origin="null"), 403)

    def test_cross_site_fetch_is_refused(self):
        self.assertEqual(self.req("POST", "/help", Sec_Fetch_Site="cross-site"), 403)

    def test_same_origin_post_passes_the_guard(self):
        self.assertEqual(self.req("POST", "/help", Origin=f"http://127.0.0.1:{self.port}"), 413)
        self.assertEqual(self.req("POST", "/help", Origin=f"http://localhost:{self.port}", Host=f"localhost:{self.port}"), 413)

    def test_post_without_origin_passes_the_guard(self):      # curl, scripts
        self.assertEqual(self.req("POST", "/help"), 413)

    def test_right_origin_but_foreign_host_is_refused(self):
        self.assertEqual(self.req("POST", "/help", host="evil.example", Origin=f"http://127.0.0.1:{self.port}"), 403)

    def test_cross_origin_get_is_refused(self):
        self.assertEqual(self.req("GET", "/state", Origin="http://evil.example"), 403)

    # uploads (PUT) must be guarded too; an empty body stops at 413 after the guard, so nothing is ever written
    def test_cross_origin_upload_is_refused(self):
        self.assertEqual(self.req("PUT", "/upload/video/a.mp4", Origin="http://evil.example"), 403)
        self.assertEqual(self.req("PUT", "/upload/video/a.mp4", Sec_Fetch_Site="cross-site"), 403)
        self.assertEqual(self.req("PUT", "/upload/video/a.mp4", host="evil.example"), 403)

    def test_same_origin_upload_passes_the_guard(self):
        self.assertEqual(self.req("PUT", "/upload/video/a.mp4", Origin=f"http://127.0.0.1:{self.port}"), 413)
        self.assertEqual(self.req("PUT", "/upload/video/a.mp4"), 413)


if __name__ == "__main__":
    unittest.main()
