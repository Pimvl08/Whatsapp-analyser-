"""Vergelijk ElevenLabs-takes: lengte, lengte na inkorten van stiltes, levendigheid en wat er gezegd wordt.

    python tools/stemcheck.py take1.mp3 take2.mp3

pitchSD = spreiding van de toonhoogte in halve tonen (hoger = meer intonatie; boven ~4 is levendig).
Lees de transcriptie na: staat er het juiste woord ("Kut" en niet "Trut")? Whisper verhoort zich soms
("Tering" wordt "Dering"); luister bij twijfel zelf.
"""
import subprocess
import sys
import numpy as np
import parselmouth
from faster_whisper import WhisperModel


def load16k(path):
    """Audio als 16 kHz mono float32 (via ffmpeg)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


model = WhisperModel("small", device="cpu", compute_type="int8")
for f in sys.argv[1:]:
    y = load16k(f)
    segs, _ = model.transcribe(y, language="nl", word_timestamps=True)
    ws = [w for s in segs for w in s.words]
    tot, prev = 0.0, None
    for w in ws:  # duur als stiltes boven 0,7 s worden ingekort (zoals make_video doet)
        if prev is not None:
            tot += min(max(w.start - prev, 0), 0.7)
        tot += w.end - w.start
        prev = w.end
    f0 = parselmouth.Sound(y.astype(np.float64), 16000).to_pitch(pitch_floor=60, pitch_ceiling=400).selected_array["frequency"]
    f0 = f0[f0 > 0]
    st = 12 * np.log2(f0 / np.median(f0))
    print(f"== {f}: {len(y) / 16000:.1f}s, ingekort {tot:.1f}s, pitchSD {np.std(st):.2f} st")
    print("   " + " ".join(w.word.strip() for w in ws))
