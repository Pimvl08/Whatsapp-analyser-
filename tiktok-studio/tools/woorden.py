"""Losse woorden met tijd (faster-whisper small), bijv. om te zien of een naam goed is uitgesproken.

Gebruik:  python tools/woorden.py stemmen/23_elon/verteller.mp3
"""
import sys, subprocess, numpy as np
from faster_whisper import WhisperModel
b=subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
y=np.frombuffer(b,np.int16).astype(np.float32)/32768
m=WhisperModel("small",device="cpu",compute_type="int8")
segs,_=m.transcribe(y,language="nl",word_timestamps=True)
out=[]
for s in segs:
    for w in s.words: out.append(f"{w.word.strip()}@{w.start:.1f}")
print(" ".join(out))
