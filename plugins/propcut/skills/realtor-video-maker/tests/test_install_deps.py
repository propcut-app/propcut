"""Tests for install_deps.py: only known packages go to pip, and nothing runs when nothing is missing."""
import pathlib, sys, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import check_setup as CS, install_deps as ID  # noqa: E402


class InstallDeps(unittest.TestCase):
    def test_nothing_missing_runs_nothing(self):
        calls = []
        with mock.patch.object(ID, "missing", return_value=[]):
            self.assertEqual(ID.install(runner=lambda c: calls.append(c) or 0), 0)
        self.assertEqual(calls, [])

    def test_only_known_package_names_reach_pip(self):
        calls = []
        ID.install(["scipy", "opencv-python", "evil-package", "--index-url=http://x"], runner=lambda c: calls.append(c) or 0)
        self.assertEqual(len(calls), 1); self.assertEqual(calls[0][-2:], ["scipy", "opencv-python"]); self.assertNotIn("evil-package", calls[0])

    def test_missing_uses_the_same_list_as_the_setup_check(self):
        with mock.patch("importlib.util.find_spec", return_value=None):
            self.assertEqual(ID.missing(), list(CS.PIP_NAMES.values()))

    def test_pip_failure_code_is_returned(self):
        self.assertEqual(ID.install(["scipy"], runner=lambda c: 3), 3)


if __name__ == "__main__":
    unittest.main()
