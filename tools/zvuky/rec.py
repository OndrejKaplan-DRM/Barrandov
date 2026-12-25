#!/usr/bin/env python3
"""Je v nahrávkách srozumitelná řeč? Každý hotový soubor (smyčky a dlouhé zvuky) projde detektorem hlasu (Silero VAD)
a rozpoznáváním řeči (Whisper small). Do hry smí jen neurčitý šum hlasů: žádná hlášení, jména ani rozhovory.
    python3 rec.py [vzor]              vypíše podíl hlasu, jistotu a rozpoznaný text"""
import glob
import json
import os
import subprocess
import sys
import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.vad import VadOptions, get_speech_timestamps

W = os.environ.get("DATA", "/home/claude/barrandov/web/data/")
Z = os.environ.get("ZVUK", "/home/claude/zvuk/")


def nacti(f):
    """16 kHz mono přes ffmpeg (vlastní čtení ve faster-whisper padá s novějším PyAV)."""
    b = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.float32)


def main():
    m = WhisperModel("small", device="cpu", compute_type="int8", download_root=Z + "whisper", local_files_only=True)
    for f in sorted(glob.glob(W + (sys.argv[1] if len(sys.argv) > 1 else "*.mp3")) if "/" not in "".join(sys.argv[1:]) else sys.argv[1:]):
        x = nacti(f)
        h = get_speech_timestamps(x, VadOptions(threshold=.5, min_speech_duration_ms=200))
        pod = sum(q["end"] - q["start"] for q in h) / max(1, len(x))
        text = []
        if pod > .02:
            seg, inf = m.transcribe(x, language="cs", vad_filter=True, beam_size=3, condition_on_previous_text=False)
            text = ["%.2f/%.2f %s" % (q.no_speech_prob, q.avg_logprob, q.text.strip()) for q in seg]
        print("%-26s %5.1f s  hlas %3.0f %%  %s" % (os.path.basename(f), len(x) / 16000, 100 * pod, json.dumps(text, ensure_ascii=False)[:400]))


if __name__ == "__main__":
    main()
