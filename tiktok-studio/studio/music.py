"""Zelfgecomponeerde achtergrondmuziek (geen licenties nodig, 100% van jou).

Stijlen:
  playful  - vrolijk en licht: marimba-arpeggio's, pizzicato-bas, shaker (~150 BPM)
  sneaky   - sluipend en komisch: staccato bas in mineur, vingerknips (~118 BPM)
  chill    - lo-fi: zachte akkoorden, boom-bap beat, vinylruis (~84 BPM)
  xmas     - playful + sleebellen

Gebruik in een script:  music: playful   (en optioneel music_db: -21)
"""
import numpy as np

SR = 44100
A4 = 440.0
NOTE = {"C": -9, "C#": -8, "Db": -8, "D": -7, "D#": -6, "Eb": -6, "E": -5, "F": -4, "F#": -3, "Gb": -3,
        "G": -2, "G#": -1, "Ab": -1, "A": 0, "A#": 1, "Bb": 1, "B": 2}


def hz(name, octave):
    return A4 * 2 ** ((NOTE[name] + 12 * (octave - 4)) / 12)


def _t(d):
    return np.arange(int(SR * d)) / SR


# ------------------------------------------------------------ instrumenten

def marimba(f, d=0.45, v=1.0):
    t = _t(d)
    x = 0.7 * np.sin(2 * np.pi * f * t) * np.exp(-t / 0.22)
    x += 0.22 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t / 0.04)
    x += 0.08 * np.sin(2 * np.pi * 9.2 * f * t) * np.exp(-t / 0.015)
    x *= np.minimum(1, t * 800)
    return v * x


def pluck(f, d=0.5, v=1.0, bright=1.0):
    t = _t(d)
    x = np.zeros_like(t)
    for k in range(1, 9):
        if k * f > 8000:
            break
        x += (1 / k) * np.sin(2 * np.pi * k * f * t) * np.exp(-t * (4 + 3.5 * k / bright))
    x *= np.minimum(1, t * 600)
    return v * 0.6 * x


def bell(f, d=1.2, v=1.0):
    t = _t(d)
    x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * dec) for m, a, dec in ((1, 0.6, 3), (2.76, 0.25, 6), (5.4, 0.12, 10)))
    return v * x * np.minimum(1, t * 900)


def epiano(f, d=1.6, v=1.0):
    t = _t(d)
    x = np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t) * np.exp(-t * 3))
    x *= np.exp(-t * 1.6) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t))
    return v * 0.5 * x * np.minimum(1, t * 300)


def kick(v=1.0):
    t = _t(0.35)
    f = 50 + 90 * np.exp(-t * 30)
    return v * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def snap(v=1.0, seed=0):
    t = _t(0.12)
    n = np.random.default_rng(seed).standard_normal(len(t))
    n = n - np.convolve(n, np.ones(6) / 6, mode="same")
    return v * 0.5 * n * np.exp(-t * 55)


def snare(v=1.0, seed=1):
    t = _t(0.25)
    n = np.random.default_rng(seed).standard_normal(len(t))
    return v * (0.35 * n * np.exp(-t * 22) + 0.3 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30))


def shaker(v=1.0, seed=2):
    t = _t(0.07)
    n = np.random.default_rng(seed).standard_normal(len(t))
    n = n - np.convolve(n, np.ones(3) / 3, mode="same")
    return v * 0.25 * n * np.sin(np.pi * t / t[-1])


def sleigh(v=1.0, seed=3):
    t = _t(0.18)
    rng = np.random.default_rng(seed)
    x = sum(np.sin(2 * np.pi * rng.uniform(5000, 7500) * t + rng.uniform(0, 6)) for _ in range(6))
    return v * 0.08 * x * np.exp(-t * 25)


def pad(freqs, d, v=1.0):
    t = _t(d)
    x = np.zeros_like(t)
    for f in freqs:
        for det in (-0.4, 0.4):
            x += np.sin(2 * np.pi * (f + det) * t)
    env = np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.3)
    return v * 0.12 * x * env


# ------------------------------------------------------------ helpers

class Track:
    def __init__(self, seconds):
        self.x = np.zeros(int(SR * (seconds + 3)))

    def add(self, sig, at, gain=1.0):
        i = int(at * SR)
        if i >= len(self.x):
            return
        n = min(len(sig), len(self.x) - i)
        self.x[i:i + n] += sig[:n] * gain


def chord_notes(root, kind, octave):
    steps = {"maj": (0, 4, 7), "min": (0, 3, 7), "maj7": (0, 4, 7, 11), "min7": (0, 3, 7, 10), "7": (0, 4, 7, 10)}[kind]
    base = hz(root, octave)
    return [base * 2 ** (s / 12) for s in steps]


# ------------------------------------------------------------ stijlen

def playful(seconds, seed=0, bells=False):
    bpm = 150
    e = 60 / bpm / 2  # achtste noot
    prog = [("F", "maj"), ("D", "min"), ("Bb", "maj"), ("C", "maj")]
    tr = Track(seconds)
    rng = np.random.default_rng(seed)
    patterns = [[0, 2, 1, 2, 0, 2, 1, 3], [0, None, 2, 1, None, 2, 3, None], [3, 2, 1, None, 0, 1, 2, None]]
    bar = 0
    t = 0.0
    while t < seconds:
        root, kind = prog[bar % 4]
        notes = chord_notes(root, kind, 4)
        notes.append(notes[0] * 2)
        pat = patterns[(bar // 4 + (1 if bar % 4 == 3 else 0)) % len(patterns)]
        for k, n in enumerate(pat):
            if n is not None:
                tr.add(marimba(notes[n] * (2 if rng.random() < 0.15 else 1)), t + k * e, 0.55 * (1.0 if k % 2 == 0 else 0.75))
        bass = chord_notes(root, kind, 2)
        for k, (n, v) in enumerate(((0, 1), (None, 0), (2, 0.7), (None, 0), (0, 0.9), (None, 0), (1, 0.6), (2, 0.6))):
            if n is not None:
                tr.add(pluck(bass[n], 0.35, bright=0.6), t + k * e, 0.9 * v)
        for k in range(8):
            tr.add(shaker(seed=bar * 8 + k), t + k * e + (0.012 if k % 2 else 0), 0.5 if k % 2 else 0.3)
            if bells and k % 2 == 1:
                tr.add(sleigh(seed=bar * 8 + k), t + k * e, 0.8)
        tr.add(kick(), t, 0.45)
        tr.add(kick(), t + 4 * e, 0.35)
        tr.add(snap(seed=bar), t + 2 * e, 0.35)
        tr.add(snap(seed=bar + 9), t + 6 * e, 0.35)
        if bar % 8 in (4, 6):
            mel = [notes[3] * 2, notes[2] * 2, notes[1] * 2]
            for k, f in enumerate(mel):
                tr.add(bell(f, 0.8), t + (k * 2 + 1) * e, 0.22)
        t += 8 * e
        bar += 1
    return tr.x


def sneaky(seconds, seed=0):
    bpm = 118
    e = 60 / bpm / 2
    tr = Track(seconds)
    # sluipende baslijn in D-mineur
    line = [("D", 2), ("F", 2), ("A", 2), ("G#", 2), ("A", 2), ("F", 2), ("D", 2), ("C#", 2),
            ("D", 2), ("F", 2), ("A", 2), ("Bb", 2), ("A", 2), ("G", 2), ("F", 2), ("E", 2)]
    stabs = {0: ("D", "min"), 2: ("Bb", "maj"), 4: ("G", "min"), 6: ("A", "7")}
    bar = 0
    t = 0.0
    while t < seconds:
        for k in range(8):
            nm, octv = line[(bar % 2) * 8 + k]
            tr.add(pluck(hz(nm, octv + 1), 0.22, bright=0.9), t + k * e, 0.8)   # octaaf hoger: hoorbaar op telefoon
        if bar % 2 == 0:
            for k in (1, 5):
                for f in chord_notes(*stabs[(bar // 2 * 2) % 8], 4):
                    tr.add(marimba(f, 0.25), t + k * e + 0.5 * e, 0.22)
        tr.add(snap(seed=bar), t + 2 * e, 0.45)
        tr.add(snap(seed=bar + 5), t + 6 * e, 0.45)
        for k in range(8):
            tr.add(shaker(seed=bar * 8 + k), t + k * e, 0.22)
        if bar % 4 == 3:
            tr.add(bell(hz("A", 5), 0.6), t + 7 * e, 0.18)
        t += 8 * e
        bar += 1
    return tr.x


def chill(seconds, seed=0):
    bpm = 84
    q = 60 / bpm
    tr = Track(seconds)
    prog = [("F", "maj7"), ("E", "min7"), ("D", "min7"), ("C", "maj7")]
    rng = np.random.default_rng(seed)
    bar = 0
    t = 0.0
    while t < seconds:
        root, kind = prog[bar % 4]
        notes = chord_notes(root, kind, 3)
        for i, f in enumerate(notes):
            tr.add(epiano(f * 2, 2.6), t + i * 0.025, 0.4)
        tr.add(pluck(chord_notes(root, kind, 2)[0], 1.2, bright=0.4), t, 0.8)
        sw = 0.06
        tr.add(kick(), t, 0.6)
        tr.add(kick(), t + 2.5 * q + sw, 0.45)
        tr.add(snare(seed=bar), t + q, 0.35)
        tr.add(snare(seed=bar + 3), t + 3 * q, 0.35)
        for k in range(8):
            tr.add(shaker(seed=bar * 8 + k), t + k * q / 2 + (sw if k % 2 else 0), 0.25)
        t += 4 * q
        bar += 1
    crackle = np.zeros_like(tr.x)
    idx = rng.integers(0, len(crackle), int(seconds * 25))
    crackle[idx] = rng.uniform(-0.3, 0.3, len(idx))
    tr.x += np.convolve(crackle, np.exp(-np.arange(40) / 6), mode="same") * 0.5
    return tr.x


STYLES = {"playful": playful, "sneaky": sneaky, "chill": chill, "xmas": lambda s, seed=0: playful(s, seed, bells=True)}


def warm_eq(x):
    """Muziek 'onder' de stem leggen: geen rommel, een gat waar de stem zit (1-4 kHz), zacht hoog."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / np.sqrt(1 + (70 / np.maximum(f, 1)) ** 4)          # highpass 70 Hz
    g *= 1 / np.sqrt(1 + (f / 5500) ** 4)                       # lowpass 5,5 kHz
    pocket = np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 2400) / 0.9) ** 2)
    g *= 10 ** (-6 * pocket / 20)                               # -6 dB rond 2,4 kHz
    g *= 10 ** (2 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 300) / 0.8) ** 2) / 20)  # beetje warmte
    return np.fft.irfft(X * g, len(x))


def make(style, seconds, seed=0):
    x = STYLES[style](seconds, seed)[: int(SR * seconds)]
    x = warm_eq(x)
    fade = int(SR * 1.2)
    x[:int(SR * 0.3)] *= np.linspace(0, 1, int(SR * 0.3))
    x[-fade:] *= np.linspace(1, 0, fade)
    peak = np.max(np.abs(x)) or 1
    return (x / peak * 0.9).astype(np.float32)


if __name__ == "__main__":
    import sys, wave
    style = sys.argv[1] if len(sys.argv) > 1 else "playful"
    x = make(style, float(sys.argv[2]) if len(sys.argv) > 2 else 20)
    with wave.open(f"{style}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    print("geschreven:", f"{style}.wav")
