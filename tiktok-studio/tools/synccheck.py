"""Controleer een eindvideo: om de paar seconden een beeld, met eronder wat de stem op dat moment zegt.

    python tools/synccheck.py output/11_wintersport.mp4 [controle.jpg]

Kijk of beeld, ondertitel en gesproken woord bij elkaar horen. Drukt ook de hele transcriptie af.
"""
import os
import subprocess
import sys
import tempfile
import numpy as np
from faster_whisper import WhisperModel
from PIL import Image, ImageDraw


def load16k(path):
    """Audio als 16 kHz mono float32 (via ffmpeg)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


vid = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(vid)[0] + "_sync.jpg"
y = load16k(vid)
dur = len(y) / 16000
segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(y, language="nl", word_timestamps=True)
words = [w for s in segs for w in s.words]
print(" ".join(w.word.strip() for w in words))
step = 3.0 if dur < 75 else 3.5
ts = [round(1.5 + i * step, 1) for i in range(int((dur - 1.5) / step) + 1)]
tiles = []
with tempfile.TemporaryDirectory() as tmp:
    for t in ts:
        f = os.path.join(tmp, f"f_{t}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", vid, "-frames:v", "1", "-vf", "scale=270:480", f])
        near = [w.word.strip() for w in words if abs((w.start + w.end) / 2 - t) < 0.6]
        im = Image.open(f).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle((0, 440, 270, 480), fill=(0, 0, 0))
        d.text((4, 444), f"{t}s: {' '.join(near)}"[:44], fill=(255, 255, 0))
        tiles.append(im)
cols = 8
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (270 * cols, 480 * rows))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * 270, (i // cols) * 480))
sheet.save(out, quality=88)
print("> " + out)
