#!/usr/bin/env python3
"""Prints the name of the engine skill PropCut hands the video to, so that name lives in one place only.
Exit code 0 = found on this computer, 4 = missing."""
import pathlib, sys

ENGINE = "lemo-opuscar"
HOME = pathlib.Path.home()


def installed():
    return any((root / ENGINE / "SKILL.md").is_file() for root in (HOME / ".claude" / "skills",))


if __name__ == "__main__":
    if installed():
        print(ENGINE); sys.exit(0)
    print("MISSING: the video engine skill is not installed on this computer."); sys.exit(4)
