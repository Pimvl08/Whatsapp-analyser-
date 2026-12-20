"""'Doorvertellen': een meeslepende verteller in plaats van losse voorgelezen zinnen.

Zo werkt het (afgekeken van hoe goede TikTok-vertellers het doen):
- Een shot wordt opgeknipt in zinnetjes (bij , . ? ! : ;) die samen in één adem worden ingesproken,
  vlot en met een diepe stem. Bij een komma halverwege loopt de toon op (spanning: "en dan...").
- Eén los woord aan het eind ("even.", "Bijna.", "Tering.") is een grapwoord: los ingesproken, trager, extra diep.
- Na "je zegt:" wordt de zin nagespeeld: hoger en levendiger dan de verteller.
- Daartussen korte, bewuste pauzes; vóór een grapwoord iets langer (comic timing).

Gebruik in een script:  flow: true   (optioneel: narrator_rate, narrator_pitch, narrator_shift,
punch_rate, punch_pitch, intonatie, komma_stijging).
Per shot kan `voice:` een ander personage laten praten (vriendin, oma): dat gaat ook in deze stijl.
"""
import hashlib, json, os, re, wave

import numpy as np

import tts

SR = tts.SR
NARRATOR = "nl-NL-MaartenNeural"


def norm(s):
    return re.sub(r"[^0-9a-zà-ÿ]", "", s.lower())


def split_phrases(text):
    """'Je wacht, niks, je bent een ninja.' -> ['Je wacht,', 'niks,', 'je bent een ninja.']"""
    parts = re.findall(r"[^,.;:?!…]+[,.;:?!…]*", text)
    return [p.strip() for p in parts if norm(p)]


SWEARS = {"tering", "kut", "shit", "godverdomme", "jezus", "fuck"}


def is_punch(phrase, last=False):
    """Een grapwoord: één los woord dat de zin afsluit ("even.", "Bijna.", "Tering.") of een losse vloek.
    Lijstjes als "eerste shotje, makkelijk, tweede shotje" lopen gewoon door."""
    ws = phrase.split()
    if len(ws) != 1 or phrase.endswith("?"):
        return False
    return phrase[-1] in ".!…" or last or norm(phrase) in SWEARS


def group(phrases):
    """[('run' | 'quote', [zinnetjes]) | ('punch', [woord])] in volgorde.
    Na "je zegt:" volgt een 'quote': die wordt nagespeeld, met een andere toon dan de verteller."""
    groups, run, kind = [], [], "run"
    for k, ph in enumerate(phrases):
        if is_punch(ph, k == len(phrases) - 1) and not (kind == "quote" and run):  # een nagespeelde zin loopt door
            if run:
                groups.append((kind, run)); run = []
            groups.append(("punch", [ph])); kind = "run"
        else:
            run.append(ph)
            if ph.endswith(":") and k < len(phrases) - 1:
                groups.append((kind, run)); run = []; kind = "quote"
    if run:
        groups.append((kind, run))
    return groups


def _pause_after(phrase, punch=False, next_punch=False):
    p = phrase.rstrip()[-1:]
    if punch:
        t = 0.24
    elif p in ".;":
        t = 0.16
    elif p in "?!":
        t = 0.14
    elif p == ":":
        t = 0.08
    else:
        t = 0.03
    if next_punch:
        t += 0.14
    return t


def _read(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() > 1:
            a = a.reshape(-1, w.getnchannels()).mean(1)
    return a


def _write(path, a):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def _settings(raw, ep):
    """stem, tempo, toon, grap-tempo, grap-toon, intonatie, verschuiving (halve tonen), komma-stijging."""
    voice = raw.get("voice", ep.get("voice", NARRATOR))
    narrator = voice == ep.get("voice", NARRATOR)
    if narrator:
        rate = raw.get("rate_flow", ep.get("narrator_rate", 26))
        pitch = raw.get("pitch_flow", ep.get("narrator_pitch", -8))
        prate, ppitch = ep.get("punch_rate", 8), ep.get("punch_pitch", -16)
        shift = ep.get("narrator_shift", -2.0)
    else:  # personage (bv. vriendin, oma): eigen stem, iets sneller dan normaal, geen extra diepte
        rate = int(str(raw.get("rate", "+12%")).replace("%", "").replace("+", ""))
        pitch = int(str(raw.get("pitch", "+0Hz")).replace("Hz", "").replace("+", ""))
        prate, ppitch = rate - 12, pitch - 8
        shift = raw.get("shift", 0.0)
    inton = raw.get("intonatie", ep.get("intonatie", 1.5))
    rise = raw.get("komma_stijging", ep.get("komma_stijging", 5.0))
    quote = dict(QUOTE, **raw.get("quote", {}))  # per shot aan te passen, bv. een oude buurman: {pitch: -30, shift: -2}
    return voice, rate, pitch, prate, ppitch, inton, shift, rise, quote


QUOTE = dict(rate=-6, pitch=+22, inton=1.6, shift=0.0)  # nagespeelde zin: iets trager, hoger, levendiger


def _req(kind, phs, st):
    voice, rate, pitch, prate, ppitch = st[:5]
    if kind == "run":
        return (" ".join(phs), voice, f"{rate:+d}%", f"{pitch:+d}Hz")
    if kind == "quote":
        q = st[8]
        return (" ".join(phs), voice, f"{rate + q['rate']:+d}%", f"{pitch + q['pitch']:+d}Hz")
    return (phs[0], voice, f"{prate:+d}%", f"{ppitch:+d}Hz")


def plan(shots_raw, ep):
    """Alle TTS-aanvragen die nodig zijn (om vooraf parallel op te halen)."""
    reqs = []
    for raw in shots_raw:
        say = str(raw.get("say", "")).strip()
        if say:
            st = _settings(raw, ep)
            reqs += [_req(kind, phs, st) for kind, phs in group(split_phrases(say))]
    return reqs


def _speak(req, cache_dir):
    text, voice, rate, pitch = req
    return tts.speak(text, voice=voice, rate=rate, pitch=pitch, cache_dir=cache_dir)


def _split_words(phs, words):
    """Welke woorden (indexen) bij welk zinnetje horen, op letters geteld."""
    idx, bounds = 0, []
    for ph in phs:
        need = len(norm(ph)); got = 0; first = idx
        while idx < len(words) and got < need:
            got += len(norm(words[idx]["w"])); idx += 1
        bounds.append((first, idx))
    if bounds:
        bounds[-1] = (bounds[-1][0], len(words))
    return bounds


def shot_audio(raw, ep, cache_dir, next_raw=None):
    """Geeft (wav, woorden, duur, pauze_na) voor één shot, of None als er niets gezegd wordt."""
    say = str(raw.get("say", "")).strip()
    if not say:
        return None
    st = _settings(raw, ep)
    voice, rate, pitch, prate, ppitch, inton, shift, rise, quote = st
    phrases = split_phrases(say)
    groups = group(phrases)

    pieces = []  # (audio, woorden-relatief, zinnetje, is_grapwoord)
    for g, (kind, phs) in enumerate(groups):
        wav, words, dur = _speak(_req(kind, phs, st), cache_dir)
        bounds = _split_words(phs, words)
        if kind == "quote":
            wav = tts.shape(wav, quote["inton"], quote["shift"])
        elif kind == "run":
            # komma midden in een doorlopende zin, of vlak voor een grapwoord: toon laten oplopen (spanning)
            next_punch = g + 1 < len(groups) and groups[g + 1][0] == "punch"
            rises = []
            for k, ph in enumerate(phs):
                if not ph.endswith(",") or not (k < len(phs) - 1 or next_punch):
                    continue
                lo, hi = bounds[k]
                if hi > lo:
                    w = words[hi - 1]
                    rises.append((w["t"] + w["d"] * 0.4, w["t"] + w["d"], rise))
            wav = tts.shape(wav, inton, shift, rises if rise else ())
        else:
            wav = tts.shape(wav, 1.0, shift)
        a = _read(wav)
        cuts = [0]
        for k in range(len(bounds) - 1):
            a_end = words[bounds[k][1] - 1]["t"] + words[bounds[k][1] - 1]["d"] if bounds[k][1] > 0 else 0
            b_start = words[bounds[k + 1][0]]["t"] if bounds[k + 1][0] < len(words) else a_end
            cuts.append(int(SR * (a_end + max(0.0, b_start - a_end) * 0.5)))
        cuts.append(len(a))
        for k, ph in enumerate(phs):
            seg = a[cuts[k]:cuts[k + 1]]
            off = cuts[k] / SR
            ws = [dict(w, t=w["t"] - off) for w in words[bounds[k][0]:bounds[k][1]]]
            pieces.append((seg, ws, ph, kind == "punch"))

    out, all_words, t = [], [], 0.0
    for k, (seg, ws, ph, punch) in enumerate(pieces):
        for w in ws:
            all_words.append({"w": w["w"], "t": round(t + w["t"], 3), "d": w["d"]})
        out.append(seg)
        t += len(seg) / SR
        if k < len(pieces) - 1:
            gap = _pause_after(ph, punch, pieces[k + 1][3])
            out.append(np.zeros(int(SR * gap), np.float32))
            t += gap
    audio = np.concatenate(out) if out else np.zeros(1, np.float32)
    next_punch = False
    if next_raw is not None:
        ng = group(split_phrases(str(next_raw.get("say", "")).strip()))
        next_punch = bool(ng) and ng[0][0] == "punch"
    tail = _pause_after(phrases[-1], groups[-1][0] == "punch", next_punch)
    if next_raw is not None and next_raw.get("voice", ep.get("voice", NARRATOR)) != voice:
        tail += 0.08  # wisseling van spreker
    key = hashlib.sha1(json.dumps([say, st, len(audio), float(np.abs(audio).sum())]).encode()).hexdigest()[:16]
    path = os.path.join(cache_dir, f"flow_{key}.wav")
    if not os.path.exists(path):
        _write(path, audio)
    return path, all_words, len(audio) / SR, tail
