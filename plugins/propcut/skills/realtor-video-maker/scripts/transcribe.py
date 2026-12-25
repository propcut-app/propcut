#!/usr/bin/env python3
"""Word timestamps for the prepared video. Usage: transcribe.py <project> [--model small.en|medium.en|large-v3-turbo] [--language en]
Reads <project>/work/aroll_full.mp4 and writes <project>/work/transcript.json [{"text","start","end"}] with faster-whisper (pip install faster-whisper).
Audio is decoded here with ffmpeg and handed over as an array, which avoids the PyAV file-open problem some installs have.
Use small.en for English (fast, about 10-20 s for 90 s of speech); pass --model large-v3-turbo --language <code> for other languages."""
import argparse, json, pathlib, subprocess, sys, time
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--model", default="small.en"); ap.add_argument("--language"); a = ap.parse_args(); import activity; activity.log(a.project, "Listening to your video and writing down every word", "reading")
W = pathlib.Path(a.project) / "work"; src = W / "aroll_full.mp4"
if not src.exists(): sys.exit("run prep_reel.py first")
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, dtype=np.float32)
from faster_whisper import WhisperModel
t0 = time.time(); m = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, info = m.transcribe(audio, word_timestamps=True, language=a.language or ("en" if a.model.endswith(".en") else None), vad_filter=True)
words = [{"text": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)} for s in segs for w in (s.words or []) if w.word.strip()]
(W / "transcript.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
print(f"{len(words)} words, language {info.language}, {time.time() - t0:.0f} s"); activity.log(a.project, f"Wrote down {len(words)} words (language: {info.language})", "reading")
