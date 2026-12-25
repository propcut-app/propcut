#!/bin/sh
# Double-click (macOS/Linux) to open PropCut in your web browser. Needs Python 3.
cd "$(dirname "$0")" && python3 intake_server.py --open --project "$HOME/PropCut-Video/$(date +%Y-%m-%d)"
