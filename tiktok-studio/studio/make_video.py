#!/usr/bin/env python3
"""
Van script (YAML) naar kant-en-klare TikTok-video (1080x1920, 30 fps).

    python studio/make_video.py afleveringen/01_kerst_schoonouders.yaml
    python studio/make_video.py afleveringen/01_kerst_schoonouders.yaml --preview   # snel, lage kwaliteit

Stappen: stem per zin (gratis, edge-tts) -> 3D-shots renderen (Blender) ->
montage met camerabeweging, ondertitels per woord en geluidseffecten -> mp4.
"""
import argparse, bisect, copy, glob, hashlib, json, math, os, re, shutil, subprocess, sys, wave

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import tts, sfx, music, chat, flow, eleven  # noqa: E402

W, H, FPS = 1080, 1920, 30
SRC_W, SRC_H = 1188, 2112  # 10% marge voor camerabeweging
FONT_CAP = os.path.join(ROOT, "assets", "fonts", "Anton-Regular.ttf")
FONT_UI = os.path.join(ROOT, "assets", "fonts", "Montserrat-ExtraBold.ttf")
YELLOW = (255, 196, 22)


# ------------------------------------------------------------------ helpers

def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def find_blender():
    if os.environ.get("BLENDER"):
        return os.environ["BLENDER"]
    for c in sorted(glob.glob("/opt/blender/*/blender")) + ["/Applications/Blender.app/Contents/MacOS/Blender"]:
        if os.path.exists(c):
            return c
    b = shutil.which("blender")
    if b:
        return b
    sys.exit("Blender niet gevonden. Installeer het gratis via blender.org of zet BLENDER=/pad/naar/blender")


def norm(s):
    return re.sub(r"[^0-9a-zà-ÿ€]", "", s.lower())


def ease(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


# ------------------------------------------------------------------ script -> tijdlijn

class Shot:
    pass


# Intonatie: per zin een andere 'stemming' (tempo %, toonhoogte Hz, volume %), bovenop het basistempo.
MOODS = {
    "normal": (0, 0, 0),
    "hype": (10, 14, 10),       # enthousiast, sneller en hoger
    "deadpan": (-12, -12, 0),   # droog, voor 'Tering.' en punchlines
    "question": (2, 9, 0),
    "whisper": (-6, -6, -25),
    "shout": (12, 22, 20),
    "sad": (-10, -10, -5),
    "fast": (18, 4, 0),
    "tense": (-4, -4, -10),     # spanning opbouwen
}
_VARIATION = [(0, 0), (5, 5), (-3, -4), (3, 8), (0, -3), (6, 2)]


def _num(s, unit):
    return int(str(s).replace(unit, "").replace("+", "") or 0)


def voice_args(raw, i, ep):
    """(tekst, stem, tempo, toon, volume, intonatie) voor één zin, met automatische variatie."""
    say = str(raw.get("say", "")).strip()
    voice = raw.get("voice", ep.get("voice", "nl-NL-MaartenNeural"))
    rate = _num(raw.get("rate", ep.get("rate", "+5%")), "%")
    pitch = _num(raw.get("pitch", ep.get("pitch", "+0Hz")), "Hz")
    vol = 0
    mood = raw.get("mood")
    if mood is None and ep.get("auto_mood", True):
        words = len(say.split())
        if say.endswith("!"):
            mood = "hype"
        elif say.endswith("?"):
            mood = "question"
        elif words <= 2:
            mood = "deadpan"
        else:
            dr, dp = _VARIATION[i % len(_VARIATION)]
            rate, pitch = rate + dr, pitch + dp
    dr, dp, dv = MOODS.get(mood or "normal", (0, 0, 0))
    rate, pitch, vol = rate + dr, pitch + dp, vol + dv
    inton = raw.get("intonatie", ep.get("intonatie", 1.6))
    return say, voice, f"{rate:+d}%", f"{pitch:+d}Hz", f"{vol:+d}%", inton


def _speak(a, cache):
    return tts.speak(*a[:5], cache_dir=os.path.join(cache, "tts"), intonation=a[5])


def build_timeline(ep, cache):
    voice = ep.get("voice", "nl-NL-MaartenNeural")
    rate = ep.get("rate", "+5%")
    pitch = ep.get("pitch", "+0Hz")
    gap_default = ep.get("gap", 0.1)
    sets = ep.get("sets", {})
    cast = ep.get("cast", {})
    shots = []
    t = ep.get("lead", 0.1)
    cur_set, cur_light = ep.get("set", "studio"), ep.get("light", "warm")
    scenes = ep.get("scenes", {})
    # alle zinnen alvast parallel inspreken (scheelt veel wachttijd)
    from concurrent.futures import ThreadPoolExecutor
    flow_mode = ep.get("flow", False)
    takes = eleven.Takes(ep, cache) if ep.get("stemmen") else None  # ElevenLabs-opnames
    ttsdir = os.path.join(cache, "tts")
    lines = [voice_args(r, i, ep) for i, r in enumerate(ep["shots"])]
    with ThreadPoolExecutor(2) as ex:  # niet te veel tegelijk: de gratis dienst knijpt dan af
        if takes:
            pass
        elif flow_mode:
            def fetch(r):
                try:
                    flow._speak(r, ttsdir)
                except RuntimeError as e:  # later in de lus nog een keer proberen
                    print("  ! ", e)
            list(ex.map(fetch, sorted(set(flow.plan(ep["shots"], ep)))))
        else:
            list(ex.map(lambda a: _speak(a, cache) if a[0] else None, lines))
    for i, raw in enumerate(ep["shots"]):
        if raw.get("cut"):  # geschrapte zin: telt mee bij het knippen van de opname, maar komt niet in de video
            continue
        if raw.get("scene"):
            base = scenes[raw["scene"]]
            raw = deep_merge(base, {k: v for k, v in raw.items() if k != "scene"})
        if raw.get("extra_props"):
            raw["props"] = list(raw.get("props", [])) + list(raw["extra_props"])
        s = Shot()
        s.i, s.raw = i, raw
        say = str(raw.get("say", "")).strip()
        s.say = say
        tail = gap_default
        if say and takes:
            wav, words, dur, tail = takes.shot_audio(i)
        elif say and flow_mode:
            nxt = ep["shots"][i + 1] if i + 1 < len(ep["shots"]) else None
            wav, words, dur, tail = flow.shot_audio(raw, ep, ttsdir, nxt)
        elif say:
            wav, words, dur = _speak(lines[i], cache)
        else:
            wav, words, dur = None, [], 0.0
        s.wav = wav
        s.speech = dur
        s.start = t
        s.dur = max(raw.get("min", 0.4 if takes else 0.6), dur + raw.get("gap", tail) + raw.get("pause", 0.0), raw.get("hold", 0.0))
        s.words = align_words(say, words, t)
        cur_set = raw.get("set", cur_set)
        cur_light = raw.get("light", cur_light)
        spec = {
            "set": sets.get(cur_set, {"type": cur_set}) if isinstance(cur_set, str) else cur_set,
            "light": cur_light,
            "chars": {},
            "props": raw.get("props", []),
            "cam": raw.get("cam", {}),
        }
        for nm, c in (raw.get("chars") or {}).items():
            if c is None:
                continue
            spec["chars"][nm] = deep_merge(cast.get(nm, {}), c)
        if raw.get("chat"):  # 2D-chatscherm i.p.v. 3D-shot
            spec = {"chat": raw["chat"]}
        s.spec = spec
        # varianten: 'then' = wissels op woord/tijd, 'talk' = mondbeweging
        s.variants = [("base", 0.0, spec)]
        for th in raw.get("then", []) or []:
            th = dict(th)
            at = th.pop("at", 0.5)
            vbase = spec
            if th.get("scene"):  # wissel naar een andere scène midden in de zin
                sc = scenes[th.pop("scene")]
                sset = sc.get("set", cur_set)
                vbase = {"set": sets.get(sset, {"type": sset}) if isinstance(sset, str) else sset,
                         "light": sc.get("light", cur_light), "props": list(sc.get("props", [])), "cam": spec.get("cam", {}),
                         "chars": {nm: deep_merge(cast.get(nm, {}), c) for nm, c in (sc.get("chars") or {}).items() if c is not None}}
            if isinstance(th.get("set"), str):
                th["set"] = sets.get(th["set"], {"type": th["set"]})
            if th.get("extra_props"):
                th["props"] = list(th.get("props", vbase.get("props", []))) + list(th.pop("extra_props"))
            if th.get("chars"):  # nieuwe personages in een wissel krijgen ook hun cast-uiterlijk
                th["chars"] = {nm: (deep_merge(cast.get(nm, {}), c) if c is not None and nm not in vbase.get("chars", {}) else c)
                               for nm, c in th["chars"].items()}
            s.variants.append(("then", resolve_time(at, s), deep_merge(vbase, th)))
        s.talk = None
        if raw.get("talk"):
            tk = raw["talk"] if isinstance(raw["talk"], dict) else {"who": raw["talk"]}
            mouth = tk.get("mouth", "o")
            open_specs = []
            for (_, _, vs) in s.variants:
                if not (vs.get("chars") or {}).get(tk["who"]):  # spreker niet in beeld (bv. na een scènewissel)
                    open_specs.append(vs)
                    continue
                o = deep_merge(vs, {"chars": {tk["who"]: {"expr_mod": {"mouth": mouth}}}})
                open_specs.append(o)
            s.talk = open_specs
        shots.append(s)
        t += s.dur
    total = t + ep.get("tail", 0.5)
    shots[-1].dur += ep.get("tail", 0.5)
    return shots, total


def resolve_time(at, s):
    """'at' = seconden na begin van de shot (getal) of een woord uit de zin -> absolute tijd."""
    if isinstance(at, (int, float)):
        return s.start + float(at)
    if re.match(r"^[0-9.]+$", str(at)):
        return s.start + float(at)
    target, _, nth = str(at).partition("#")  # "nog#2" = het tweede 'nog' in de zin
    target, nth = norm(target), int(nth or 1)
    for w in s.words:
        if norm(w["w"]).startswith(target) or target in norm(w["w"]):
            nth -= 1
            if nth == 0:
                return w["t"]
    print(f"  ! woord '{at}' niet gevonden in: {s.say}")
    return s.start + s.dur / 2


def align_words(say, words, t0):
    """Woordtijden uit TTS + leestekens uit het script (voor ondertitels en zinsafbreking)."""
    toks = say.split()
    out, j = [], 0
    for w in words:
        nw = norm(w["w"])
        k = j
        while k < len(toks) and nw and nw not in norm(toks[k]):
            k += 1
        tok = toks[k] if k < len(toks) else w["w"]
        if k < len(toks):
            j = k
        is_last_part = k < len(toks) and norm(tok).endswith(nw)
        punct = re.findall(r"[?!.,:;…]+$", tok)
        disp = re.sub(r"^[\"'“”‘(]+|[\"”’).,:;…]+$", "", w["w"]) or w["w"]
        p = punct[0] if (punct and is_last_part) else ""
        if "?" in p or "!" in p:
            disp += p.replace(".", "").replace(",", "")[:2]
        out.append({"w": disp, "t": t0 + w["t"], "d": w["d"], "brk": bool(p)})
        if is_last_part:
            j = k + 1
    # 's nachts, 't, 'n: apostrof terug en aan het volgende woord vast, anders staat er een losse "S" in beeld
    i = 0
    while i < len(out) - 1:
        if out[i]["w"].lower() in ("s", "t", "n") and re.search(r"['’]" + out[i]["w"] + r"\s", say, re.I):
            a, b = out[i], out.pop(i + 1)
            out[i] = dict(b, w="'" + a["w"] + " " + b["w"], t=a["t"], d=b["t"] + b["d"] - a["t"])
        i += 1
    return out


# ------------------------------------------------------------------ renders

def spec_file(spec, preview):
    # 2/3 resolutie + Lanczos-upscale is visueel gelijk aan volle resolutie en ~2,5x sneller
    w, h, smp = (SRC_W // 3, SRC_H // 3, 8) if preview else (SRC_W * 2 // 3, SRC_H * 2 // 3, 16)
    key = hashlib.sha1(json.dumps([spec, w, h, smp, KIT_VERSION], sort_keys=True).encode()).hexdigest()[:14]
    return f"r_{key}.png", w, h, smp


# Verhoog dit als je iets aan blender_kit.py verandert waardoor BESTAANDE shots er anders uit moeten zien.
# (Nieuwe props/decors toevoegen hoeft niet: dan blijft de cache van oude afleveringen geldig.)
KIT_VERSION = "k2"


def render_all(shots, cache, preview):
    rdir = os.path.join(cache, "renders")
    os.makedirs(rdir, exist_ok=True)
    jobs, seen = [], set()

    def need(spec):
        fn, w, h, smp = spec_file(spec, preview)
        if "chat" in spec:  # chatscherm: direct met Pillow tekenen op volle resolutie
            # een foto uit een bestand telt mee in de naam: is het plaatje nieuw, dan wordt de chat opnieuw getekend
            fotos = [m["foto"] for m in spec["chat"].get("msgs", []) if isinstance(m.get("foto"), str)]
            stamps = [os.path.getmtime(os.path.join(ROOT, f)) for f in fotos if os.path.isfile(os.path.join(ROOT, f))]
            if stamps:
                fn = spec_file(dict(spec, _fotos=stamps), preview)[0]
            fn = "c_" + fn[2:]
            if not os.path.exists(os.path.join(rdir, fn)):
                chat.draw(spec["chat"], SRC_W, SRC_H, os.path.join(rdir, fn))
            seen.add(fn)
            return os.path.join(rdir, fn)
        if fn not in seen and not os.path.exists(os.path.join(rdir, fn)):
            jobs.append({"out": fn, "w": w, "h": h, "samples": smp, "spec": spec})
        seen.add(fn)
        return os.path.join(rdir, fn)

    for s in shots:
        s.files = [need(v[2]) for v in s.variants]
        s.talk_files = [need(o) for o in s.talk] if s.talk else None
    if jobs:
        print(f"> Blender: {len(jobs)} shots renderen ...", flush=True)
        jf = os.path.join(cache, f"jobs_{os.getpid()}.json")  # eigen bestand: twee renders tegelijk zitten elkaar niet in de weg
        json.dump(jobs, open(jf, "w"))
        p = subprocess.Popen([find_blender(), "-b", "--factory-startup", "-P", os.path.join(HERE, "blender_kit.py"), "--", jf, rdir],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        n = 0
        log = []
        for line in p.stdout:
            log.append(line)
            if line.startswith("RENDERED"):
                n += 1
                print(f"  [{n}/{len(jobs)}] klaar", flush=True)
        p.wait()
        missing = [j["out"] for j in jobs if not os.path.exists(os.path.join(rdir, j["out"]))]
        if missing:
            print("".join(log[-40:]))
            sys.exit(f"Blender faalde voor {len(missing)} shots")
    else:
        print("> Alle shots staan al in de cache")


# ------------------------------------------------------------------ ondertitels

class Captions:
    def __init__(self, size=118):
        self.size = size
        self.font = ImageFont.truetype(FONT_CAP, size)
        self.cache = {}

    def chunks(self, shots, max_words=3, max_chars=16):
        out = []
        for s in shots:
            cur = []
            for w in s.words:
                cur.append(w)
                txt = " ".join(x["w"] for x in cur)
                if len(cur) >= max_words or len(txt) >= max_chars or w["brk"]:
                    out.append(cur); cur = []
            if cur:
                out.append(cur)
            # chunk eindigt bij start volgende chunk of einde shot
        res = []
        for i, c in enumerate(out):
            res.append({"words": c, "start": c[0]["t"]})
        for i, c in enumerate(res):
            nxt = res[i + 1]["start"] if i + 1 < len(res) else 1e9
            c["end"] = min(nxt, c["words"][-1]["t"] + c["words"][-1]["d"] + 0.9)
        return res

    def image(self, chunk, hi):
        key = (id(chunk), hi)
        if key in self.cache:
            return self.cache[key]
        words = [w["w"].upper() for w in chunk["words"]]
        f = self.font
        sw = 11
        space = f.getlength(" ")
        widths = [f.getlength(w) for w in words]
        total = sum(widths) + space * (len(words) - 1)
        lines = [list(range(len(words)))]
        if total > W - 140 and len(words) > 1:
            half = len(words) // 2 + (len(words) % 2)
            lines = [list(range(half)), list(range(half, len(words)))]
        widest = max(sum(widths[i] for i in ln) + space * (len(ln) - 1) for ln in lines)
        if widest > W - 100:  # te lang woord ("NEGENTIENACHTENNEGENTIG"): kleiner, zodat het in beeld past
            f = ImageFont.truetype(FONT_CAP, int(self.size * (W - 100) / widest))
            sw = max(6, int(sw * (W - 100) / widest))
            space = f.getlength(" ")
            widths = [f.getlength(w) for w in words]
        asc, desc = f.getmetrics()
        lh = asc + desc
        img_w = int(min(W, max(sum(widths[i] for i in ln) + space * (len(ln) - 1) for ln in lines) + 2 * sw + 20))
        img_h = int(lh * len(lines) + 2 * sw + 20)
        im = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
        # schaduw
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        ds = ImageDraw.Draw(sh)
        for li, ln in enumerate(lines):
            lw = sum(widths[i] for i in ln) + space * (len(ln) - 1)
            x = (img_w - lw) / 2
            y = sw + 10 + li * lh
            for i in ln:
                fill = YELLOW if i == hi else (255, 255, 255)
                ds.text((x + 6, y + 8), words[i], font=f, fill=(0, 0, 0, 150), stroke_width=sw, stroke_fill=(0, 0, 0, 150))
                d.text((x, y), words[i], font=f, fill=fill, stroke_width=sw, stroke_fill=(10, 10, 14))
                x += widths[i] + space
        out = Image.alpha_composite(sh, im)
        self.cache[key] = out
        return out


def text_badge(text, size=58, pad=26):
    f = ImageFont.truetype(FONT_UI, size)
    lines = text.split("\n")
    lw = max(f.getlength(l) for l in lines)
    asc, desc = f.getmetrics()
    lh = asc + desc + 6
    im = Image.new("RGBA", (int(lw + pad * 2), int(lh * len(lines) + pad * 2 - 6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=22, fill=(255, 255, 255, 245))
    for i, l in enumerate(lines):
        d.text(((im.width - f.getlength(l)) / 2, pad + i * lh - 4), l, font=f, fill=(18, 18, 22))
    return im


def draw_hud(fr, text, t, live=None):
    """Beeld door de slimme bril: groene hoeken, REC-lampje en een label (regels met \\n). live = aantal kijkers."""
    d = ImageDraw.Draw(fr)
    g = (90, 255, 150)
    x0, y0, x1, y1, n = 70, 330, W - 70, 1210, 110
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line((x, y, x + sx * n, y), fill=g, width=9)
        d.line((x, y, x, y + sy * n), fill=g, width=9)
    f = ImageFont.truetype(FONT_UI, 44)
    if int(t * 2) % 2 == 0:
        d.ellipse((x0 + 32, y0 + 34, x0 + 68, y0 + 70), fill=(255, 45, 45))
    d.text((x0 + 84, y0 + 24), f"LIVE  {live}" if live else "REC", font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(10, 20, 15))
    f = ImageFont.truetype(FONT_UI, 54)
    y = y0 + 105
    for line in [l for l in text.split("\n") if l]:
        w = f.getlength(line)
        d.rectangle((x0 + 28, y, x0 + 28 + w + 36, y + 76), fill=(8, 30, 18))
        d.text((x0 + 46, y + 4), line, font=f, fill=g)
        y += 88


def pop_text(text, size=190, color=YELLOW, angle=-8):
    f = ImageFont.truetype(FONT_CAP, size)
    tw = f.getlength(text)
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (int(tw + 80), int(asc + desc + 80)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((40, 40), text, font=f, fill=color, stroke_width=14, stroke_fill=(15, 15, 20))
    return im.rotate(angle, expand=True, resample=Image.BICUBIC)


# ------------------------------------------------------------------ camera (2D)

def cam_state(s, t, tt):
    """zoom en verschuiving (fractie) voor shot s op absolute tijd t."""
    mv = s.raw.get("move", "push")
    p = (t - s.start) / max(0.01, s.dur)
    dt = t - s.start
    z, ox, oy = 1.0, 0.0, 0.0
    if mv == "push":
        z = 1.0 + 0.07 * ease(p)
    elif mv == "pull":
        z = 1.09 - 0.08 * ease(p)
    elif mv == "punch":
        z = 1.0 + 0.2 * math.exp(-dt * 11) + 0.05 * p
    elif mv == "static":
        z = 1.03
    elif mv == "pan_left":
        z, ox = 1.1, 0.035 - 0.07 * ease(p)
    elif mv == "pan_right":
        z, ox = 1.1, -0.035 + 0.07 * ease(p)
    elif mv == "rise":
        z, oy = 1.1, 0.035 - 0.07 * ease(p)
    elif mv == "drop":
        z, oy = 1.1, -0.035 + 0.07 * ease(p)
    if s.raw.get("snap") is not None:
        ts = tt["snap"]
        if t >= ts:
            z += 0.22 * ease((t - ts) / 0.09)
    if s.raw.get("shake") is not None:
        ts = tt["shake"]
        if t >= ts:
            k = math.exp(-(t - ts) * 7)
            ox += 0.022 * k * math.sin((t - ts) * 63)
            oy += 0.016 * k * math.cos((t - ts) * 51)
    is_chat = bool(s.raw.get("chat"))
    if is_chat:  # chatscherm: rustiger zoomen, anders vallen de berichten buiten beeld
        z = 1.0 + (z - 1.0) * 0.35
    focus = s.raw.get("focus", [0.5, 0.42] if is_chat else None)
    if focus:  # inzoomen naar dit punt (fracties van het beeld) i.p.v. het midden
        ox += (focus[0] - 0.5) * (1 - 1 / z)
        oy += (focus[1] - 0.5) * (1 - 1 / z)
    return z, ox, oy


def frame_from(img, z, ox, oy):
    sw, sh = img.size
    cw, ch = sw / z, sh / z
    cx = sw / 2 + ox * sw
    cy = sh / 2 + oy * sh
    x0 = min(max(0, cx - cw / 2), sw - cw)
    y0 = min(max(0, cy - ch / 2), sh - ch)
    return img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


# ------------------------------------------------------------------ audio

def read_wav(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(axis=1)
    return a


def parse_sfx(s):
    out = []
    items = s.raw.get("sfx", [])
    if isinstance(items, str):
        items = [items]
    for it in items:
        name, _, at = it.partition("@")
        vol = 1.0
        if "*" in name:
            name, v = name.split("*")
            vol = float(v)
        t = resolve_time(at, s) if at else s.start
        out.append((name.strip(), t, vol))
    return out


def mix_audio(shots, total, ep, path):
    n = int(total * sfx.SR) + sfx.SR
    voice = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)
    for s in shots:
        if s.wav:
            a = read_wav(s.wav) * s.raw.get("vol", 1.0)
            i = int(s.start * sfx.SR)
            voice[i:i + len(a)] += a[: n - i]
        for name, t, vol in parse_sfx(s):
            x = sfx.get(name) * 0.55 * vol * ep.get("sfx_volume", 1.0)
            i = int(t * sfx.SR)
            fx[i:i + len(x)] += x[: n - i]
    mix = voice + fx
    if ep.get("music"):
        if ep["music"] in music.STYLES:
            m = music.make(ep["music"], total, ep.get("music_seed", 0))
        else:
            mpath = os.path.join(ROOT, ep["music"])
            tmp = path + ".music.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", mpath, "-t", f"{total:.2f}", "-ac", "1", "-ar", str(sfx.SR), tmp], check=True)
            m = read_wav(tmp)
            os.remove(tmp)
        m = m[:n]
        # niveau t.o.v. de stem: standaard ~19 dB zachter (zoals in het voorbeeld), iets extra zacht tijdens praten
        active = np.abs(voice) > 0.02
        v_rms = np.sqrt(np.mean(voice[active] ** 2)) if active.any() else 0.1
        m_rms = np.sqrt(np.mean(m ** 2)) or 1
        lvl = v_rms / m_rms * 10 ** (ep.get("music_db", -19) / 20)
        env = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
        duck = 1.0 - 0.3 * np.clip(env * 12, 0, 1)
        mix[: len(m)] += m * lvl * duck[: len(m)]
    peak = np.max(np.abs(mix)) or 1
    mix = mix / peak * 0.89
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    raw = path + ".raw.wav"
    with wave.open(raw, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sfx.SR)
        w.writeframes(pcm.tobytes())
    # TikTok-luidheid (~ -14 LUFS)
    # stem iets voller en 'radio-achtig': lage rommel weg, aanwezigheid erbij, lichte compressie, dan TikTok-luidheid
    # stemkleur 'warm' = voller; 'helder' = minder dreun, meer aanwezigheid (lichter, naar voren, zoals TikTok-vertellers)
    kleur = ep.get("stemkleur", "naturel" if ep.get("stemmen") else "helder" if ep.get("flow") else "warm")
    if kleur == "naturel":  # ElevenLabs klinkt al goed: alleen lage rommel weg
        eq = "highpass=f=70,"
    elif kleur == "helder":
        eq = "highpass=f=80,equalizer=f=500:t=q:w=1.2:g=-2,equalizer=f=1800:t=q:w=1:g=2.5,"
    else:
        eq = "highpass=f=70,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3200:t=q:w=1.2:g=3,"
    chain = eq + "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2"
    # eerst de luidheid meten, dan precies naar -14 LUFS versterken (loudnorm alleen blijft bij veel dynamiek te zacht)
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", chain + ",loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                           "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    gain = -14.0 - float(m["input_i"])  # gewoon versterken + begrenzer: houdt de dynamiek van de stem heel
    ln = f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", chain + "," + ln,
                    "-ar", str(sfx.SR), "-ac", "2", path], check=True)
    # controle op het eindresultaat; zit het er nog naast, dan één keer bijstellen
    chk = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    off = -14.0 - float(json.loads(chk[chk.rindex("{"):chk.rindex("}") + 1])["input_i"])
    if abs(off) > 0.2:
        tmp = path + ".tmp.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-af", f"volume={off:.2f}dB,alimiter=limit=0.84:level=false",
                        "-ar", str(sfx.SR), "-ac", "2", tmp], check=True)
        os.replace(tmp, path)
    os.remove(raw)
    # envelope per frame (voor mondbeweging)
    hop = sfx.SR // FPS
    env = np.array([np.sqrt(np.mean(voice[i:i + hop] ** 2)) if i < n else 0 for i in range(0, n, hop)])
    return env


# ------------------------------------------------------------------ montage

def compose(ep, shots, total, audio_path, env, out_path):
    caps = Captions(ep.get("caption_size", 118))
    chunks = caps.chunks(shots, ep.get("caption_words", 3), ep.get("caption_chars", 16))
    starts = [c["start"] for c in chunks]
    shot_starts = [s.start for s in shots]
    imgs = {}

    def load(p):
        if p not in imgs:
            im = Image.open(p).convert("RGB")
            if im.size != (SRC_W, SRC_H):
                im = im.resize((SRC_W, SRC_H), Image.LANCZOS)
            imgs[p] = im
        return imgs[p]

    # gebeurtenissen per shot vooraf uitrekenen
    for s in shots:
        s.tt = {}
        for key in ("snap", "shake", "pop_at"):
            if s.raw.get(key) is not None:
                v = s.raw[key]
                s.tt[key.replace("_at", "")] = s.start if v is True else (s.start + v if isinstance(v, (int, float)) else resolve_time(v, s))
        if s.raw.get("pop") and "pop" not in s.tt:
            s.tt["pop"] = s.start + 0.05
        s.pop_img = pop_text(s.raw["pop"], s.raw.get("pop_size", 190)) if s.raw.get("pop") else None
    hook = text_badge(ep["hook"]) if ep.get("hook") else None
    hook_until = ep.get("hook_seconds", shots[0].start + shots[0].dur + (shots[1].dur if len(shots) > 1 else 0))
    wm = None
    if ep.get("watermark"):
        f = ImageFont.truetype(FONT_UI, 34)
        wm = Image.new("RGBA", (int(f.getlength(ep["watermark"]) + 20), 60), (0, 0, 0, 0))
        ImageDraw.Draw(wm).text((10, 8), ep["watermark"], font=f, fill=(255, 255, 255, 150), stroke_width=2, stroke_fill=(0, 0, 0, 90))

    cap_y = int(H * ep.get("caption_y", 0.68))
    nframes = int(math.ceil(total * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", audio_path, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out_path]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(nframes):
        t = f / FPS
        si = max(0, bisect.bisect_right(shot_starts, t) - 1)
        s = shots[si]
        vi = 0
        for k, (_, at, _) in enumerate(s.variants):
            if t >= at:
                vi = k
        path = s.files[vi]
        if s.talk_files and f < len(env) and env[f] > 0.02 and (f // 3) % 2 == 0 and s.start + 0.05 < t < s.start + s.speech:
            path = s.talk_files[vi]
        z, ox, oy = cam_state(s, t, s.tt)
        fr = frame_from(load(path), z, ox, oy)
        # flits bij harde overgang
        if s.raw.get("flash") and t - s.start < 0.1:
            fr = Image.blend(fr, Image.new("RGB", (W, H), (255, 255, 255)), 0.7 * (1 - (t - s.start) / 0.1))
        if s.raw.get("tint"):
            # knipperend gekleurd licht (alarm, politie, disco)
            a = 0.12 + 0.2 * (0.5 + 0.5 * math.sin(2 * math.pi * s.raw.get("tint_hz", 3) * t))
            fr = Image.blend(fr, Image.new("RGB", (W, H), s.raw["tint"]), a)
        if s.raw.get("hud"):
            draw_hud(fr, str(s.raw["hud"]), t, s.raw.get("hud_live"))
        if s.pop_img is not None and t >= s.tt["pop"]:
            dt = t - s.tt["pop"]
            sc = 0.6 + 0.55 * ease(dt / 0.08) - 0.15 * ease((dt - 0.08) / 0.1)
            pim = s.pop_img.resize((max(1, int(s.pop_img.width * sc)), max(1, int(s.pop_img.height * sc))), Image.BILINEAR)
            py = int(H * s.raw.get("pop_y", 0.3))
            fr.paste(pim, ((W - pim.width) // 2, py - pim.height // 2), pim)
        if hook is not None and t < hook_until:
            fr.paste(hook, ((W - hook.width) // 2, int(H * 0.13)), hook)
        if wm is not None:
            fr.paste(wm, ((W - wm.width) // 2, int(H * 0.045)), wm)
        ci = bisect.bisect_right(starts, t) - 1
        if ci >= 0 and t < chunks[ci]["end"]:
            c = chunks[ci]
            hi = 0
            for k, w in enumerate(c["words"]):
                if t >= w["t"]:
                    hi = k
            im = caps.image(c, hi)
            dt = t - c["start"]
            sc = 1.0 if dt > 0.12 else 0.82 + 0.26 * ease(dt / 0.07) - 0.08 * ease((dt - 0.07) / 0.05)
            if abs(sc - 1.0) > 0.01:
                im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
            fr.paste(im, ((W - im.width) // 2, cap_y - im.height // 2), im)
        ff.stdin.write(fr.tobytes())
        if f % (FPS * 10) == 0:
            print(f"  montage {t:5.1f}s / {total:.1f}s", flush=True)
    ff.stdin.close()
    ff.wait()


def cover(ep, shots, out_jpg):
    c = ep.get("cover", {})
    si = c.get("shot", 0)
    s = shots[min(si, len(shots) - 1)]
    vi = c.get("variant", -1)  # welk beeld van de shot: 0 = het eerste, -1 = het laatste (standaard)
    im = frame_from(Image.open(s.files[vi]).convert("RGB").resize((SRC_W, SRC_H)), 1.05, 0, 0)
    title = c.get("text", ep.get("title", ""))
    if title:
        f = ImageFont.truetype(FONT_CAP, 150)
        d = ImageDraw.Draw(im)
        lines = [l for part in title.upper().split("\n") for l in wrap(part, f, W - 120)]
        y = int(H * c.get("y", 0.2))  # cover.y = hoogte van de tekst (0..1), standaard bovenin
        for i, l in enumerate(lines):
            col = YELLOW if i == len(lines) - 1 else (255, 255, 255)
            d.text(((W - f.getlength(l)) / 2, y), l, font=f, fill=col, stroke_width=14, stroke_fill=(10, 10, 14))
            y += 170
    im.save(out_jpg, quality=92)


def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        nxt = (cur + " " + w).strip()
        if f.getlength(nxt) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = nxt
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--preview", action="store_true", help="snelle lage-kwaliteit versie")
    ap.add_argument("--out", default=os.path.join(ROOT, "output"))
    ap.add_argument("--stills", action="store_true", help="alleen shots renderen + contactsheet, geen video")
    a = ap.parse_args()
    ep = yaml.safe_load(open(a.episode))
    name = os.path.splitext(os.path.basename(a.episode))[0]
    cache = os.path.join(ROOT, "cache")
    os.makedirs(a.out, exist_ok=True)
    print(f"> {ep.get('title', name)}")
    print("> Stem genereren ...", flush=True)
    shots, total = build_timeline(ep, cache)
    print(f"  {len(shots)} shots, {total:.1f} seconden")
    render_all(shots, cache, a.preview)
    suffix = "_preview" if a.preview else ""
    if a.stills:
        sheet(shots, os.path.join(a.out, f"{name}{suffix}_shots.jpg"))
        return
    audio = os.path.join(cache, f"{name}{suffix}.wav")
    env = mix_audio(shots, total, ep, audio)
    out = os.path.join(a.out, f"{name}{suffix}.mp4")
    print("> Montage ...", flush=True)
    compose(ep, shots, total, audio, env, out)
    cover(ep, shots, os.path.join(a.out, f"{name}{suffix}_cover.jpg"))
    if ep.get("post"):
        open(os.path.join(a.out, f"{name}_post.txt"), "w").write(ep["post"].strip() + "\n")
    print(f"> Klaar: {out}")


def sheet(shots, path):
    files = [f for s in shots for f in s.files]
    cols = 8
    tw, th = 216, 384
    rows = (len(files) + cols - 1) // cols
    im = Image.new("RGB", (cols * tw, rows * th), "black")
    for i, f in enumerate(files):
        im.paste(Image.open(f).convert("RGB").resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    im.save(path, quality=85)
    print("> Contactsheet:", path)


if __name__ == "__main__":
    main()
