"""Luidheid per 0,1 s (dB) van een geluidsbestand of mp4, bijv. om de zucht aan begin en eind te vinden.

Gebruik:  python tools/luidheid.py output/23_elon.mp4 0 2      (van 0 tot 2 seconden)
"""
import sys, subprocess, numpy as np
b=subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
y=np.frombuffer(b,np.int16).astype(np.float32)/32768
st=float(sys.argv[2]) if len(sys.argv)>2 else 0; en=float(sys.argv[3]) if len(sys.argv)>3 else len(y)/16000
h=int(0.1*16000)
out=[]
for i in range(int(st*10), int(en*10)):
    seg=y[i*h:(i+1)*h]
    if len(seg)==0: break
    db=20*np.log10(np.sqrt((seg**2).mean())+1e-9)
    out.append(f"{i/10:.1f}:{int(db)}")
print(" ".join(out))
