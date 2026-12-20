"""Contactsheet van álle beelden per shot (ook de wissels uit 'then:'), met nummer en zin erboven.

    python tools/contactsheet.py afleveringen/12_geen_sneeuw.yaml output/check            # alles
    python tools/contactsheet.py afleveringen/12_geen_sneeuw.yaml output/check 9,17,26    # alleen deze shots

Draai eerst `make_video.py ... --preview --stills`, dan bestaan de renders. Maakt output/check_0.jpg, _1.jpg ...
(14 beelden per blad). Label "9.1" = shot 9 (telt vanaf 0, zonder cut-shots), wissel 1. Zwart beeld = de camera
staat in een personage of een muur. Chatschermen worden overgeslagen.
"""
import os
import sys

import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "studio"))
import make_video as mv  # noqa: E402

ep = yaml.safe_load(open(sys.argv[1]))
shots, total = mv.build_timeline(ep, os.path.join(ROOT, "cache"))
only = set(int(x) for x in sys.argv[3].split(",")) if len(sys.argv) > 3 else None
items = []
for i, s in enumerate(shots):
    if only is not None and i not in only:
        continue
    for k, (kind, t, spec) in enumerate(s.variants):
        if "chat" in spec:
            continue
        fn = mv.spec_file(spec, True)[0]
        items.append((f"{i}.{k} {s.say[:28]}", os.path.join(ROOT, "cache", "renders", fn)))
tw, th, cols = 264, 470, 7
font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Montserrat-ExtraBold.ttf"), 14)
for p in range(0, len(items), cols * 2):
    chunk = items[p:p + cols * 2]
    rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 22)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for n, (lab, f) in enumerate(chunk):
        x, y = (n % cols) * tw, (n // cols) * (th + 22)
        if os.path.exists(f):
            sheet.paste(Image.open(f).convert("RGB").resize((tw, th)), (x, y + 22))
        else:
            d.text((x + 5, y + 100), "ONTBREEKT", fill=(255, 0, 0), font=font)
        d.text((x + 3, y + 3), lab, fill=(255, 220, 80), font=font)
    out = f"{sys.argv[2]}_{p // (cols * 2)}.jpg"
    sheet.save(out, quality=85)
    print(out)
