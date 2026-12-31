"""Stem uit ElevenLabs: één doorlopende opname per stem, automatisch in shots geknipt.

Waarom: een verteller die het hele verhaal in één keer vertelt klinkt meeslepend (emotie loopt door,
natuurlijke pauzes), losse zinnetjes klinken voorgelezen.

Gebruik in een script:

    stemmen:
      verteller: stemmen/04_ex_appen/verteller.mp3   # de hele aflevering in één take
      ex: stemmen/04_ex_appen/ex.mp3                 # een ander personage, eigen take
    shots:
      - say: "oud en nieuw, huisfeestje bij Daan,"    # zonder 'stem:' = verteller
      - say: "Wie is dit?"
        stem: ex

De opname wordt met Whisper (woordtijden) op de tekst van de shots gelegd. Elke shot loopt van de
stilste plek vóór zijn eerste woord tot de stilste plek na zijn laatste woord, zodat de shots achter
elkaar weer precies de opname vormen. Alleen stiltes langer dan `max_stilte` (standaard 0,7 s) worden
ingekort; daar kan dan bijv. de zin van een ander personage tussen.

De tekst voor ElevenLabs (met tags als [excited], [whispers], HOOFDLETTERS voor nadruk) staat in
`stemmen/<aflevering>/*.txt`; de `say:`-tekst in het script is wat er als ondertitel komt.
"""
import difflib, hashlib, json, os, re, subprocess, unicodedata, wave

import numpy as np

SR = 44100
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODEL = None


def norm(s):
    """Kleine letters, zonder accenten en leestekens: 'Eén,' en 'één' worden allebei 'een'."""
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^0-9a-z]", "", "".join(c for c in s if not unicodedata.combining(c)))


def _load(path, sr=SR):
    """mp3/wav -> mono float32 (standaard 44,1 kHz)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def _whisper(path, cache_dir):
    """Woordtijden van de opname (gecachet per bestand)."""
    global _MODEL
    h = hashlib.sha1(open(path, "rb").read()).hexdigest()[:12]
    out = os.path.join(cache_dir, f"whisper_{h}.json")
    if os.path.exists(out):
        return json.load(open(out))
    from faster_whisper import WhisperModel
    if _MODEL is None:
        _MODEL = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = _MODEL.transcribe(_load(path, 16000), language="nl", word_timestamps=True, beam_size=5)
    words = [{"w": w.word.strip(), "s": w.start, "e": w.end} for s in segs for w in s.words]
    os.makedirs(cache_dir, exist_ok=True)
    json.dump(words, open(out, "w"), ensure_ascii=False)
    return words


def align(tokens, words):
    """Leg de scriptwoorden op de Whisper-woorden (op letterniveau, zodat 'ex-appen' ≈ 'ex appen' en
    verhoorde woorden geen kwaad kunnen). Geeft per scriptwoord (start, eind) in seconden."""
    cijfer = dict(zip("123456789", "een twee drie vier vijf zes zeven acht negen".split()))  # Whisper schrijft soms '3' voor 'drie'
    letters = lambda t: cijfer.get(norm(t), norm(t))
    sc, spans = "", []
    for t in tokens:
        a = len(sc); sc += letters(t); spans.append((a, len(sc)))
    wc, ts, te = "", [], []
    for w in words:
        n = letters(w["w"])
        for j in range(len(n)):
            ts.append(w["s"] + (w["e"] - w["s"]) * j / len(n))
            te.append(w["s"] + (w["e"] - w["s"]) * (j + 1) / len(n))
        wc += n
    st = [None] * len(sc); en = [None] * len(sc)
    for b in difflib.SequenceMatcher(None, sc, wc, autojunk=False).get_matching_blocks():
        for k in range(b.size):
            st[b.a + k], en[b.a + k] = ts[b.b + k], te[b.b + k]
    known = [i for i in range(len(sc)) if st[i] is not None]
    if not known:
        raise RuntimeError("opname past niet bij de tekst van de shots")
    # gaten (verhoorde woorden) lineair invullen tussen de bekende letters
    for arr in (st, en):
        xs = np.array(known, float); ys = np.array([arr[i] for i in known])
        for i in range(len(sc)):
            if arr[i] is None:
                arr[i] = float(np.interp(i, xs, ys))
    return [(st[a], en[b - 1]) if b > a else (None, None) for a, b in spans]


def _quiet_point(a, t0, t1):
    """Stilste moment (10 ms-blokjes) tussen t0 en t1."""
    i0, i1 = int(max(0, t0) * SR), int(min(len(a) / SR, t1) * SR)
    hop = SR // 100
    if i1 - i0 < 2 * hop:
        return (t0 + t1) / 2
    e = [np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(i0, i1 - hop, hop)]
    k = int(np.argmin(e))
    return (i0 + k * hop + hop // 2) / SR


class Takes:
    def __init__(self, ep, cache):
        self.ep = ep
        self.dir = os.path.join(cache, "eleven")
        os.makedirs(self.dir, exist_ok=True)
        self.max_gap = ep.get("max_stilte", 0.7)
        self.segs = {}
        by_take = {}
        for i, raw in enumerate(ep["shots"]):
            if str(raw.get("say", "")).strip():
                by_take.setdefault(raw.get("stem", "verteller"), []).append(i)
        for name, idx in by_take.items():
            path = os.path.join(ROOT, ep["stemmen"][name])
            self._cut(path, idx, ep["shots"])

    def _cut(self, path, idx, shots):
        a = _load(path)
        dur = len(a) / SR
        words = _whisper(path, self.dir)
        toks, owner = [], []
        for i in idx:
            for t in str(shots[i]["say"]).split():
                if norm(t):
                    toks.append(t); owner.append(i)
        times = align(toks, words)
        first = {i: min(k for k, o in enumerate(owner) if o == i) for i in idx}
        last = {i: max(k for k, o in enumerate(owner) if o == i) for i in idx}
        bounds = []  # (start, eind) per shot in de opname
        for n, i in enumerate(idx):
            s0 = times[first[i]][0]
            if n == 0:  # aanloop: houd een zucht of ademhaling vóór het eerste woord (bv. aanloop: 1.0)
                start = max(0.0, s0 - float(shots[i].get("aanloop", 0.12)))
            else:
                start = bounds[-1][2]
            if n + 1 < len(idx):
                e1 = times[last[i]][1]
                s_next = times[first[idx[n + 1]]][0]
                gap = s_next - e1
                if gap > self.max_gap:  # lange stilte: inkorten (ruimte voor een ander personage)
                    end = _quiet_point(a, e1 + 0.05, e1 + self.max_gap / 2 + 0.1)
                    nxt = _quiet_point(a, s_next - self.max_gap / 2 - 0.1, s_next - 0.05)
                    aan = shots[idx[n + 1]].get("aanloop")
                    if aan:  # houd de zucht vóór deze zin (bv. het slot "Het is weer zover.")
                        nxt = max(end, min(nxt, s_next - float(aan)))
                else:
                    end = nxt = _quiet_point(a, e1 - 0.06, s_next + 0.06)
            else:
                end = nxt = min(dur, times[last[i]][1] + 0.35)
            bounds.append((start, end, nxt))
        for n, i in enumerate(idx):
            start, end, _ = bounds[n]
            seg = a[int(start * SR):int(end * SR)].copy()
            fade = int(0.004 * SR)
            if len(seg) > 2 * fade:
                seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
            out = os.path.join(self.dir, f"seg_{hashlib.sha1((path + str(start) + str(end)).encode()).hexdigest()[:12]}.wav")
            with wave.open(out, "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                w.writeframes((np.clip(seg, -1, 1) * 32767).astype(np.int16).tobytes())
            ws = [{"w": re.sub(r"[?!.,:;…]+$", "", toks[k]), "t": max(0.0, times[k][0] - start), "d": max(0.05, times[k][1] - times[k][0])}
                  for k in range(len(toks)) if owner[k] == i]
            self.segs[i] = (out, ws, len(seg) / SR)

    def shot_audio(self, i):
        """(wav, woorden, duur, staart) in hetzelfde formaat als flow.shot_audio; staart = 0 want de
        pauzes zitten al in de opname."""
        wav, ws, d = self.segs[i]
        return wav, ws, d, 0.0
