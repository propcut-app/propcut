"""Runs only inside the repository: the committed release must be signed and match the files (so a forgotten tools/release.py fails here)."""
import json, pathlib, sys, unittest

root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / "scripts"))
import integrity as IG  # noqa: E402
PJ = root.parents[1] / ".claude-plugin" / "plugin.json"


@unittest.skipUnless(PJ.exists(), "not inside the repository")
class Release(unittest.TestCase):
    def test_release_is_signed_and_complete(self):
        r = IG.verify(root); self.assertTrue(r["ok"], "run python tools/release.py, then commit: " + json.dumps(r))

    def test_versions_agree(self):
        v = (root / "VERSION").read_text().strip()
        self.assertEqual(json.loads(PJ.read_text(encoding="utf-8"))["version"], v)
        self.assertIn(f'"version": "{v}"', (root.parents[3] / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
