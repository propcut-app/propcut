"""Tests for the signed-release check (integrity.py): changed, deleted and added files are found, a forged manifest is refused."""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import integrity as IG, sig25519 as S  # noqa: E402

SK = bytes(range(1, 33)); PK = S.public_key(SK).hex()


def sign_tree(root, version="1.0.0", sk=SK):
    (root / "VERSION").write_text(version + "\n")
    mb = IG.build_manifest(root, version); (root / "MANIFEST.json").write_bytes(mb); (root / "MANIFEST.sig").write_text(S.sign(mb, sk).hex())


class Integrity(unittest.TestCase):
    def setUp(self):
        self.old = IG.PUBLIC_KEY; IG.PUBLIC_KEY = PK
        self.tmp = tempfile.TemporaryDirectory(); self.root = pathlib.Path(self.tmp.name)
        (self.root / "scripts").mkdir(); (self.root / "ui").mkdir()
        (self.root / "scripts" / "a.py").write_text("print('a')\n"); (self.root / "ui" / "x.html").write_text("<p>x</p>")
        sign_tree(self.root)

    def tearDown(self): IG.PUBLIC_KEY = self.old; self.tmp.cleanup()

    def test_untouched_release_is_ok(self):
        r = IG.verify(self.root); self.assertTrue(r["ok"], r); self.assertEqual(r["version"], "1.0.0")

    def test_changed_deleted_and_added_files_are_found(self):
        (self.root / "scripts" / "a.py").write_text("print('hacked')\n"); (self.root / "ui" / "x.html").unlink(); (self.root / "scripts" / "new_feature.py").write_text("1\n")
        r = IG.verify(self.root); self.assertFalse(r["ok"])
        self.assertEqual((r["modified"], r["missing"], r["extra"]), (["scripts/a.py"], ["ui/x.html"], ["scripts/new_feature.py"]))

    def test_things_that_are_not_program_files_are_ignored(self):
        for n in ("zip-install.flag", "smtp.json", "START-HERE.txt", "scripts/open_propcut.bat", ".watching"): (self.root / n).write_text("x")
        (self.root / "scripts" / "__pycache__").mkdir(); (self.root / "scripts" / "__pycache__" / "a.cpython-312.pyc").write_bytes(b"x"); (self.root / ".backup").mkdir(); (self.root / ".backup" / "o.py").write_text("x")
        self.assertTrue(IG.verify(self.root)["ok"])

    def test_forged_manifest_or_signature_is_refused(self):
        evil = S.sign(b"x", bytes(32)).hex(); mb = (self.root / "MANIFEST.json").read_bytes()
        (self.root / "MANIFEST.sig").write_text(evil); self.assertFalse(IG.verify(self.root)["signature_ok"])           # signed with another key
        sign_tree(self.root)
        man = json.loads(mb); man["files"]["scripts/a.py"] = IG.sha(b"print('hacked')\n"); (self.root / "MANIFEST.json").write_text(json.dumps(man))
        self.assertFalse(IG.verify(self.root)["ok"])                                                                         # list edited after signing
        (self.root / "MANIFEST.sig").unlink(); self.assertFalse(IG.verify(self.root)["ok"])                                 # no signature at all


if __name__ == "__main__":
    unittest.main()
