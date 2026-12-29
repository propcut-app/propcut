---
name: propcut-engine
description: PropCut's video engine. Directs and produces one finished vertical short video from a realtor's footage in a chosen style. Called by realtor-video-maker after the scene plan is approved; not meant to be started by hand.
---

# PropCut video engine

You make the finished short video. realtor-video-maker has already prepared the footage, the transcript, the chosen style, the approved scenes and the brief.

1. Find the engine skill installed on this computer: run `python "<realtor-video-maker skill folder>/scripts/engine_name.py"`. It prints one skill name, or says the engine is missing and what to tell the realtor.
2. Invoke that skill with the Skill tool and pass on everything you were given (project folder, `work/aroll_full.mp4`, `work/transcript.json`, the style, the approved scenes, the brief). Follow its instructions to the end and deliver the video as `<project>/lemo/<name>.mp4`.
3. Hand the file path back to realtor-video-maker, which adds the scene pictures and posts the result.

If the engine is missing, stop and tell the realtor in plain words that the video engine is not installed yet; do not make the video any other way.
