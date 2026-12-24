"""Tijdlijn van een aflevering: start en lengte per shot, en per beeld (variant).
Markeert elk beeld langer dan 2,6 s met "LANG" (regel: geen beeld langer dan 2,6 s; totaal max 45 s).

Gebruik (vanuit tiktok-studio/):  python tools/tijdlijn.py afleveringen/23_elon.yaml
"""
import sys, yaml; sys.path.insert(0,'studio'); import make_video as mv
ep = yaml.safe_load(open(sys.argv[1])); shots,total=mv.build_timeline(ep,'cache')
print("totaal", round(total,2))
for s in shots:
    ts=[0]+[v[1]-s.start for v in s.variants[1:]]+[s.dur]
    segs=[round(ts[j+1]-ts[j],2) for j in range(len(ts)-1)]
    flag=" <-- LANG" if max(segs)>2.6 else ""
    print(s.i, round(s.start,2), round(s.dur,2), segs, s.say[:45], flag)
