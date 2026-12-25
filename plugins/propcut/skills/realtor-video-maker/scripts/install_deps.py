#!/usr/bin/env python3
"""Installs the Python packages PropCut needs, once, before the first video.

Run it:  python install_deps.py            (shows what is missing and installs it with pip)
         python install_deps.py --check    (only shows what would be installed)
It installs only the packages listed in check_setup.PIP_NAMES from the official Python package index (PyPI), nothing else,
and sends nothing about you anywhere. Total download is roughly 100 MB the first time (OpenCV and SciPy are the big ones).
Programs such as Claude Code, ffmpeg and Node.js are not installed by this script; check_setup.py tells you how to get them.
"""
import importlib.util, json, pathlib, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_setup as CS  # noqa: E402


def missing():
    """pip names of the packages that are not installed yet, in a fixed order."""
    return [pip for mod, pip in CS.PIP_NAMES.items() if importlib.util.find_spec(mod) is None]


def install(names=None, runner=subprocess.call):
    """pip-install the missing packages. Only names from CS.PIP_NAMES are ever passed to pip. Returns the pip exit code (0 = nothing to do or success)."""
    allowed = set(CS.PIP_NAMES.values())
    todo = [n for n in (missing() if names is None else names) if n in allowed]
    if not todo: return 0
    return runner([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *todo])


if __name__ == "__main__":
    todo = missing()
    if not todo: print("All Python packages are already installed."); sys.exit(0)
    print("Missing Python packages: " + ", ".join(todo) + "  (about 100 MB in total, from pypi.org)")
    if "--check" in sys.argv: sys.exit(1)
    code = install(todo)
    left = missing()
    print("Done." if not left else "Still missing: " + ", ".join(left) + ". Run again, or install them by hand with: python -m pip install " + " ".join(left))
    sys.exit(0 if not left else (code or 1))
