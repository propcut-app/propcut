---
description: Open the PropCut interface in your web browser to build a realtor video
---

Open the PropCut interface for the realtor now, following Step 0 of the realtor-video-maker skill.

1. Choose the project folder `~/PropCut-Video/<today's date or listing name>` and create it.
2. Run `python "${CLAUDE_PLUGIN_ROOT}/skills/realtor-video-maker/scripts/intake_server.py" --open --project <folder>` in the background (try `python3` if `python` is not found) and read the printed address. If it says a server is already running, that is fine: it just shows the page again.
3. Tell the realtor in one or two lines that the page is open and what to do there (upload the video, pick a style, write the prompt, add photos). Do not paste the form into chat.
4. Start `python "${CLAUDE_PLUGIN_ROOT}/skills/realtor-video-maker/scripts/wait_for.py" <folder> brief` in the background so you are woken when they submit, then continue with the scene plan as the skill describes.
