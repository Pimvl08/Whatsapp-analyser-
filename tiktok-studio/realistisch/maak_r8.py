"""Hyperrealistische video uit AI-foto's met dieptekaarten (2,5D-camera), grote titels en ondertitels.
Gebruik: python maak_r8.py WERKMAP [still t1 t2 ...]   (werkmap: b_<naam>.jpg, d_<naam>.npy, voice.wav, start/gas/plons.mp3)"""
import sys, os, subprocess, wave, math
import numpy as np, cv2
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]
sys.path.insert(0, os.path.join(H, "..", "studio")); import sfx
cv2.setNumThreads(1)
FPS, BW, BH = 30, 1080, 1920
WIT, ROOD, GROEN, GEEL = (255, 255, 255), (255, 45, 48), (70, 225, 120), (255, 200, 30)
# eind, foto, zoom van->naar, midden (x,y), parallax (x,y) van->naar, effecten, titels [(van, klein, GROOT, kleur)]
S = [
 (1.68, "oma", 1.25, 1.42, (.60, .30), (-9, 9), {"schud": 7}, []),
 (3.45, "hero", 1.0, 1.10, (.50, .52), (-16, 16), {"aan": 1, "flikker": 1}, [(2.05, "Je vader kocht een", "AUTO", WIT)]),
 (5.25, "achter", 1.12, 1.03, (.50, .50), (18, -18), {"flikker": 1}, [(3.5, "Hij zei: iets", "PRAKTISCHS", WIT)]),
 (6.75, "wiel", 1.05, 1.22, (.45, .48), (-16, 16), {"dreun": 1}, [(5.4, "Audi", "R8", ROOD)]),
 (8.10, "hero", 1.5, 1.72, (.68, .56), (16, -10), {"dreun": 1}, [(6.8, "Vermogen", "#620 PK", WIT)]),
 (9.65, "super", 1.0, 1.10, (.50, .50), (-18, 18), {"regen": .6}, [(8.15, "Afstand tot de supermarkt", "OM DE HOEK", WIT)]),
 (12.10, "stoelen", 1.22, 1.36, (.50, .44), (-14, 14), {}, [(9.7, "Stoelen", "2", WIT), (11.05, "Gezin", "4", ROOD)]),
 (14.45, "motor", 1.16, 1.02, (.50, .55), (14, -14), {}, [(12.15, "Jouw oude plek", "...", WIT), (13.25, "Jouw oude plek", "V10", ROOD)]),
 (16.72, "krat", 1.02, 1.12, (.58, .52), (-14, 14), {"flikker": 1}, [(14.5, "Kofferbak", "112 LITER", WIT)]),
 (18.38, "krat", 1.7, 1.95, (.68, .535), (10, -10), {}, [(16.75, "Getest op", "BIER", GROEN)]),
 (20.95, "hero", 1.0, 1.55, (.52, .55), (0, 0), {"snel": 1, "schud": 5}, [(18.4, "Van 0 naar 100", "@", WIT)]),
 (23.48, "oma", 1.02, 1.5, (.60, .24), (-12, 12), {"schud": 6}, [(22.1, "Oma is weer", "GELOVIG", GEEL)]),
 (26.05, "drempel", 1.28, 1.05, (.55, .58), (-16, 16), {"regen": .7}, [(23.6, "Drempels in de straat", "4", WIT)]),
 (28.75, "straat", 1.14, 1.0, (.50, .60), (16, -16), {"regen": .5}, [(26.1, "Parkeert nu", "2 STRATEN VERDER", WIT), (27.9, "En daarna", "LOPEN", ROOD)]),
 (31.10, "museum", 1.0, 1.08, (.50, .52), (-16, 16), {}, [(28.85, "Niet meer gemaakt sinds", "2024", WIT)]),
 (32.98, "museum", 1.35, 1.48, (.62, .54), (-14, 14), {}, [(31.15, "Je vader noemt dat een", "INVESTERING", GROEN)]),
 (34.75, "museum", 1.5, 1.35, (.34, .54), (14, -14), {}, [(33.05, "Je moeder noemt dat een", "WAARSCHUWING", ROOD)]),
 (36.62, "achter", 1.35, 1.5, (.60, .52), (-14, 14), {"flikker": 1}, [(34.85, "Breng je me", "NAAR SCHOOL?", WIT)]),
 (39.42, "gordel", 1.0, 1.16, (.38, .57), (-14, 14), {}, [(36.7, "Jouw stoel", "BEZET", ROOD), (38.6, "Krat bier", "MET GORDEL", GROEN)]),
 (40.88, "bus", 1.0, 1.08, (.50, .45), (-16, 16), {"regen": 1}, [(39.5, "Jij gaat met de", "BUS", WIT)]),
 (42.60, "bus", 1.25, 1.36, (.56, .44), (16, -16), {"regen": 1, "plons": 1}, [(40.95, "Ingehaald", "1X", WIT), (41.85, "Ingehaald", "2X", ROOD)]),
 (44.60, "bus", 1.75, 2.0, (.505, .30), (-10, 10), {"regen": 1}, []),
]
C = [(0.3, "HET IS WEER ZOVER"), (1.93, "JE VADER HEEFT"), (2.45, "EEN AUTO GEKOCHT"), (3.55, "IETS PRAKTISCHS"), (4.52, "ZEI HIJ"), (5.42, "EEN AUDI R8"),
 (7.0, "620 PK"), (8.3, "VOOR DE SUPERMARKT"), (9.05, "OM DE HOEK"), (9.78, "HIJ HEEFT TWEE STOELEN"), (11.04, "WIJ ZIJN MET Z'N VIEREN"),
 (12.25, "WAAR JIJ ALTIJD ZAT"), (13.24, "ZIT NU EEN V10"), (14.6, "DE KOFFERBAK?"), (15.38, "DAAR PAST ÉÉN KRAT BIER IN"), (16.88, "DAT HEEFT HIJ"), (17.27, "ALS EERSTE GETEST"),
 (18.52, "VAN NUL NAAR HONDERD"), (19.43, "IN 3,1 SECONDEN"), (21.06, "OMA ZAT ERNAAST"), (22.16, "OMA IS WEER GELOVIG"), (23.6, "DAN DE DREMPELS"), (24.62, "ONZE STRAAT HEEFT ER VIER"),
 (26.18, "HIJ PARKEERT NU"), (26.7, "TWEE STRATEN VERDER"), (27.9, "EN LOOPT"), (28.9, "AUDI MAAKT HEM"), (29.45, "SINDS 2024 NIET MEER"), (31.18, "JE VADER NOEMT DAT"), (31.9, "EEN INVESTERING"),
 (33.06, "JE MOEDER NOEMT DAT"), (33.9, "EEN WAARSCHUWING"), (34.88, "JIJ VRAAGT OF HIJ JE"), (35.75, "NAAR SCHOOL BRENGT"), (36.72, "MAAR OP JOUW STOEL"), (37.43, "STAAT AL EEN KRAT BIER"), (38.62, "MET GORDEL"),
 (39.52, "DUS JIJ GAAT MET DE BUS"), (40.96, "HIJ HAALT JE IN"), (41.84, "TWEE KEER"), (42.85, "HET IS WEER ZOVER")]
DUUR = S[-1][0]; F = os.path.join(H, "..", "assets", "fonts")
fa = lambda s: ImageFont.truetype(f"{F}/Anton-Regular.ttf", s)
fm = lambda s: ImageFont.truetype(f"{F}/Montserrat-ExtraBold.ttf", s)
_t = {}


def tekst(regels, dik=5):
    """regels: [(tekst, font, kleur)] linksonder elkaar -> float RGBA met zachte schaduw."""
    k = str([(r[0], r[1].size, r[2]) for r in regels])
    if k not in _t:
        hs = [int(f.size * 1.28) for _, f, _ in regels]; b = int(max(f.getlength(t) for t, f, _ in regels)) + 80
        im = Image.new("RGBA", (b, sum(hs) + 60), (0, 0, 0, 0)); sch = Image.new("L", im.size, 0)
        d, e, y = ImageDraw.Draw(im), ImageDraw.Draw(sch), 20
        for (t, f, c), h in zip(regels, hs):
            e.text((40, y), t, font=f, fill=255, stroke_width=dik); d.text((40, y), t, font=f, fill=c + (255,)); y += h
        a = np.asarray(im).astype(np.float32); s = cv2.GaussianBlur(np.asarray(sch).astype(np.float32), (0, 0), 9) / 255 * .85
        al = a[..., 3] / 255; tot = al + s * (1 - al)
        rgb = np.where(tot[..., None] > 0, a[..., :3] * al[..., None] / np.maximum(tot, 1e-4)[..., None], 0)
        _t[k] = np.dstack([rgb[..., ::-1], tot])
    return _t[k]


def plak(f, L, x, y, al=1.0):
    h, w = L.shape[:2]; x, y = int(x), int(y); x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, BW), min(y + h, BH)
    if x1 <= x0 or y1 <= y0: return
    s = L[y0 - y:y1 - y, x0 - x:x1 - x]; a = s[..., 3:] * al; f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a


_b = {}
yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
VIG = 1 - .42 * np.clip(np.hypot((xx - BW / 2) / BW, (yy - BH / 2) / BH) * 1.35, 0, 1)[..., None] ** 2.2
BOVEN = (1 - .45 * np.clip(1 - yy / 700, 0, 1))[..., None]
KORREL = np.random.default_rng(3).standard_normal((BH + 200, BW + 200, 1)).astype(np.float32) * 4.2


def beeld(t):
    i = next(k for k, s in enumerate(S) if t < s[0] or k == len(S) - 1); t0 = S[i - 1][0] if i else 0
    eind, naam, z0, z1, (cx, cy), (p0, p1), fx, titels = S[i]; u = (t - t0) / (eind - t0); e = u if "snel" not in fx else u ** 1.7
    if naam not in _b: _b.clear(); _b[naam] = (cv2.imread(f"{W}/b_{naam}.jpg"), np.load(f"{W}/d_{naam}.npy"))
    im, d = _b[naam]; ih, iw = d.shape; z = z0 + (z1 - z0) * e
    px = (p0 + (p1 - p0) * e) * 2.2; py = math.sin(t * 1.3) * 3
    s = fx.get("schud", 0); rnd = lambda q: math.sin(t * q) + math.sin(t * q * 1.73 + 1)
    jx, jy = s * rnd(41) + 2 * rnd(2.1), s * rnd(53) + 2 * rnd(2.7)
    if "plons" in fx:
        for q in (40.95, 41.85): jx += 22 * math.exp(-9 * max(t - q, 0)) * math.sin(t * 70) * (t >= q)
    if "dreun" in fx: z *= 1 + .05 * math.exp(-(t - t0) * 9)
    k = iw / BW; hx, hy = iw / 2 / z, ih / 2 / z                     # blijf binnen de foto
    mx = np.clip(cx * iw, hx, iw - hx); my = np.clip(cy * ih, hy, ih - hy)
    gx, gy = mx + (xx - BW / 2 + jx) * k / z, my + (yy - BH / 2 + jy) * k / z
    gx, gy = gx.astype(np.float32), gy.astype(np.float32); X, Y = gx, gy; duw = .05 * (e - .5)
    for _ in range(2):                                                 # dichtbij beweegt meer dan ver weg
        D = cv2.remap(d, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - .4
        X = (gx - px * D / z - (gx - mx) * duw * D * 2).astype(np.float32); Y = (gy - py * D / z - (gy - my) * duw * D * 2).astype(np.float32)
    f = cv2.remap(im, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
    if "snel" in fx and e > .03:
        kl = cv2.resize(f, (540, 960)); acc = np.zeros_like(kl); N = 14
        for q in range(N):
            M = cv2.getRotationMatrix2D((540 * .52, 960 * .53), 0, 1 + .34 * e * q / N); acc += cv2.warpAffine(kl, M, (540, 960), borderMode=cv2.BORDER_REPLICATE)
        r = np.clip(np.hypot((xx - BW * .52) / 560, (yy - BH * .53) / 330) - .75, 0, 1)[..., None] * min(1, e * 4); f = f * (1 - r) + cv2.resize(acc / N, (BW, BH)) * r * 1.15
    if "regen" in fx:
        n = int(190 * fx["regen"]); g = np.random.default_rng(5); R = np.zeros((BH, BW), np.float32)
        a, b, v = g.uniform(-50, BW + 200, n), g.uniform(0, BH + 300, n), g.uniform(2300, 3900, n)
        for q in range(n):
            y = (b[q] + v[q] * t) % (BH + 300) - 150; x = a[q] - y * .09; l = v[q] / 42
            cv2.line(R, (int(x), int(y)), (int(x - l * .09), int(y + l)), .16 + .2 * (v[q] - 2300) / 1600, 1 + (v[q] > 3300), cv2.LINE_AA)
        f += cv2.GaussianBlur(R, (0, 0), .9)[..., None] * 190
    licht = 1.0
    if "aan" in fx:
        q = t - t0; licht = .12 if q < .16 else 1.1 if q < .22 else .25 if q < .3 else 1.25 if q < .36 else 1
    elif "flikker" in fx: licht = 1 - .16 * (math.sin(t * 23) > .93) - .03 * (1 + math.sin(t * 9))
    if "dreun" in fx: licht += .5 * math.exp(-(t - t0) * 14)
    f = 255 * (np.clip(f, 0, 255) / 255) ** .88 * licht * 1.1 * VIG * BOVEN
    a, b = np.random.default_rng(int(t * 30)).integers(0, 200, 2); f += KORREL[a:a + BH, b:b + BW]
    # titels
    if t < 1.68:
        f[150:395, 70:1010] = f[150:395, 70:1010] * .06 + np.array([250, 250, 250]) * .94
        for r, y in (("POV: je vader koopt", 172), ("een 'PRAKTISCHE' auto", 274)):
            fo = fm(68 if y < 200 else 66); im_ = Image.new("L", (940, 100)); ImageDraw.Draw(im_).text((470, 48), r, font=fo, fill=255, anchor="mm")
            m = np.asarray(im_)[..., None] / 255.; f[y:y + 100, 70:1010] *= 1 - m * .93
    T = [x for x in titels if t >= x[0]]
    if T:
        v, kl, gr, kleur = T[-1]; q = t - v; in_ = 1 - (1 - min(q / .22, 1)) ** 3
        if gr == "#620 PK": gr = f"{int(620 * (1 - (1 - min(q / .75, 1)) ** 3))} PK"
        if gr == "@":
            w = min(q / 2.1, 1); gr = f"{int(100 * w ** .75)} KM/U"
            c = (870, 560); R = 118; lay = f.copy(); cv2.circle(lay, c, R, (12, 12, 12), -1, cv2.LINE_AA); f[:] = f * .35 + lay * .65
            cv2.circle(f, c, R, (255, 255, 255), 6, cv2.LINE_AA)
            for m in range(12): h = m * math.pi / 6; cv2.line(f, (int(c[0] + 96 * math.sin(h)), int(c[1] - 96 * math.cos(h))), (int(c[0] + 108 * math.sin(h)), int(c[1] - 108 * math.cos(h))), (220, 220, 220), 3, cv2.LINE_AA)
            h = w * 3.1 * 2 * math.pi / 4; cv2.line(f, c, (int(c[0] + 86 * math.sin(h)), int(c[1] - 86 * math.cos(h))), (48, 45, 255), 7, cv2.LINE_AA)
            plak(f, tekst([(f"{3.1 * w:.1f}".replace(".", ",") + " s", fa(56), WIT)]), 770, 670)
        g = 215 if len(gr) < 6 else 165 if len(gr) < 11 else 138 if len(gr) < 13 else 112
        plak(f, tekst([(kl, fa(62), WIT), (gr, fa(g), kleur)]), 40 - 90 * (1 - in_), 185, in_)
    cap = [x for x in C if t >= x[0]]
    if cap:
        v, tx = cap[-1]; fo = fa(78 if len(tx) < 20 else 64); q = min((t - v) / .1, 1); L = tekst([(tx, fo, WIT)], 7)
        if t - v < 2.4 and (v >= t0 - .05 or t < t0): plak(f, L, (BW - L.shape[1]) / 2, 1345 + 14 * (1 - q), q)
    return np.clip(f, 0, 255).astype(np.uint8)


def stuk(a):
    i, n0, n1 = a; p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{BW}x{BH}", "-r", "30", "-i", "-", "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", f"{W}/p{i:02d}.mp4"], stdin=subprocess.PIPE)
    for n in range(n0, n1): p.stdin.write(beeld(n / FPS).tobytes())
    p.stdin.close(); p.wait(); print(i, end=" ", flush=True); return i


def geluid():
    R = 44100; N = int(DUUR * R); uit = np.zeros(N + R * 6)
    def lees(p): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{W}/{p}", "-ac", "1", "-ar", str(R), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).astype(float)
    def leg(x, t, v, mx=None):
        x = x[:int(mx * R)].copy() if mx else x.copy(); k = min(int(.12 * R), len(x) // 3); x[-k:] *= np.linspace(1, 0, k); a = int(t * R); m = min(len(x), len(uit) - a); uit[a:a + m] += x[:m] * v
    norm = lambda x: x / (np.abs(x).max() + 1e-9)
    # donkere, rustige beat (eigen muziek): sub, hihats, clap, piano
    b = 60 / 92; rng = np.random.default_rng(1); mz = np.zeros(N + R * 4)
    def m(x, t, v): a = int(t * R); q = min(len(x), len(mz) - a); mz[a:a + q] += x[:q] * v
    hz = lambda n: 440 * 2 ** ((n - 69) / 12)
    for k in range(int(DUUR / (b * 4)) + 1):
        g = [33, 33, 29, 31][k % 4]; t0 = k * b * 4
        for o, l in ((0, 1.4), (1.5, .8), (2.75, .9)):
            tt = np.arange(int(l * b * R)) / R; m(np.tanh(2.2 * np.sin(2 * np.pi * (hz(g) * tt + 1.1 * (1 - np.exp(-tt * 32))))) * np.exp(-tt * 1.8), t0 + o * b, .34)
        tt = np.arange(int(.2 * R)) / R; m(rng.standard_normal(len(tt)) * np.exp(-tt * 26), t0 + 2 * b, .10)
        for h in range(16):
            if h % 2 == 0 or rng.random() < .3: tt = np.arange(int(.05 * R)) / R; m(np.diff(rng.standard_normal(len(tt) + 1)) * np.exp(-tt * 95), t0 + h * b / 4, .035 if h % 4 else .05)
        for o, nn in ((0, 57), (.75, 60), (1.5, 64), (3, [63, 62, 60, 59][k % 4])):
            tt = np.arange(int(1.9 * R)) / R; m(sum(np.sin(2 * np.pi * hz(nn + 12) * q * tt) / q ** 1.9 * np.exp(-tt * (2.2 + q)) for q in (1, 2, 3, 4)), t0 + o * b, .07)
    mz = mz[:len(uit)]; mz[N - int(.9 * R):N] *= np.linspace(1, 0, int(.9 * R)); uit[:len(mz)] += mz * .62
    st, ga, pl = norm(lees("start.mp3")), norm(lees("gas.mp3")), norm(lees("plons.mp3"))
    leg(ga, 0, .55, 1.6); leg(st[int(5.85 * R):], 5.2, .55, 2.6); leg(ga, 18.35, .6, 4.0); leg(pl[int(.3 * R):], 40.8, .5, .95); leg(pl[int(.3 * R):], 41.7, .65, 2.0)
    lib = lambda n: norm(np.asarray(sfx.LIB[n](), float))
    for s in S:
        for q in s[7]: leg(lib("boom"), q[0], .2, .7); leg(lib("tick"), q[0], .12)
    for s in S[:-1]: leg(lib("whoosh"), max(s[0] - .14, 0), .10)
    leg(lib("buzz"), 1.68, .18, .35); leg(lib("bell"), 22.16, .3); leg(lib("scratch"), 33.02, .22); leg(lib("klik"), 38.66, .5); leg(lib("ding"), 17.3, .25)
    v = lees("voice.wav"); omh = np.convolve(np.abs(v), np.ones(4410) / 4410, "same"); omh = np.clip(omh / .05, 0, 1)
    uit[:len(v)] *= 1 - .5 * omh; uit[:len(v)] += v * 1.9; uit = np.tanh(uit[:N] * .8)
    o = wave.open(f"{W}/mix.wav", "w"); o.setparams((1, 2, R, 0, "NONE", "")); o.writeframes((uit * 32000).astype(np.int16).tobytes()); o.close()


if __name__ == "__main__":
    if sys.argv[2:3] == ["still"]:
        ts = [float(x) for x in sys.argv[3:]]
        with Pool(4) as p: r = p.map(beeld, ts)
        r = [cv2.resize(x, (270, 480), interpolation=cv2.INTER_AREA) for x in r]; r += [r[0] * 0] * (-len(r) % 8)
        cv2.imwrite(f"{W}/stills.jpg", np.vstack([np.hstack(r[k:k + 8]) for k in range(0, len(r), 8)])); sys.exit()
    k = (cv2.imread(f"{W}/b_hero.jpg")[96:2016, 54:1134].astype(np.float32) / 255) ** .85 * 265
    plak(k, tekst([("Je vader koopt een", fa(88), WIT), ("PRAKTISCHE", fa(200), ROOD), ("AUTO", fa(200), WIT)]), 50, 330); cv2.imwrite(f"{W}/cover.jpg", np.clip(k, 0, 255).astype(np.uint8), [1, 94])
    tot = int(DUUR * FPS); gr = [0] + [int(round(s[0] * FPS)) for s in S[:-1]] + [tot]
    with Pool(4) as p: p.map(stuk, [(i, a, b) for i, (a, b) in enumerate(zip(gr, gr[1:]))], chunksize=1)
    geluid(); open(f"{W}/l.txt", "w").write("".join(f"file 'p{i:02d}.mp4'\n" for i in range(len(S))))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", f"{W}/l.txt", "-i", f"{W}/mix.wav", "-af", "loudnorm=I=-13.4:TP=-1.5:LRA=9", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-shortest", "-movflags", "+faststart", f"{W}/r8.mp4"], check=True); print("klaar")
