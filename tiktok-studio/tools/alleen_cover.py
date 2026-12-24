"""Alleen de cover (jpg) opnieuw maken, zonder de hele video te renderen.

Gebruik (vanuit tiktok-studio/):  python tools/alleen_cover.py afleveringen/23_elon.yaml output/23_elon_cover.jpg
"""
import sys, os, yaml
sys.path.insert(0, 'studio'); import make_video as mv
ep_path, out = sys.argv[1], sys.argv[2]
ep = yaml.safe_load(open(ep_path))
shots, total = mv.build_timeline(ep, 'cache')
mv.render_all(shots, 'cache', False)
mv.cover(ep, shots, out)
print('cover:', out)
