"""Zelf-gesynthetiseerde geluidseffecten (geen licenties nodig)."""
import numpy as np

SR = 44100


def _t(d):
    return np.arange(int(SR * d)) / SR


def _noise(n, seed=0):
    return np.random.default_rng(seed).standard_normal(n)


def _lowpass(x, k):
    k = max(1, int(k))
    return np.convolve(x, np.ones(k) / k, mode="same")


def whoosh(d=0.38):
    t = _t(d)
    n = _noise(len(t), 1)
    env = np.sin(np.pi * t / d) ** 2
    lo = _lowpass(n, 18)
    hi = n - _lowpass(n, 4)
    mix = np.linspace(0, 1, len(t))
    return 0.35 * env * (lo * (1 - mix) * 2.2 + hi * mix * 0.5)


def pop(d=0.09):
    t = _t(d)
    f = 900 * np.exp(-t * 30) + 250
    ph = 2 * np.pi * np.cumsum(f) / SR
    return 0.5 * np.sin(ph) * np.exp(-t * 45)


def crack(d=0.35):
    t = _t(d)
    out = np.zeros(len(t))
    rng = np.random.default_rng(4)
    for k, at in enumerate((0.0, 0.05, 0.09, 0.16)):
        i = int(at * SR)
        m = int(0.05 * SR)
        seg = rng.standard_normal(m) * np.exp(-np.arange(m) / SR * 90) * (1.0 - 0.18 * k)
        out[i:i + m] += seg[: len(out) - i]
    out += 0.7 * np.sin(2 * np.pi * 70 * t) * np.exp(-t * 18)
    return 0.55 * out


def thud(d=0.45):
    t = _t(d)
    f = 95 * np.exp(-t * 6) + 40
    ph = 2 * np.pi * np.cumsum(f) / SR
    return 0.9 * np.sin(ph) * np.exp(-t * 9) + 0.15 * _lowpass(_noise(len(t), 2), 6) * np.exp(-t * 40)


def boom(d=1.4):
    """Zware 'punchline'-boem."""
    t = _t(d)
    f = 120 * np.exp(-t * 3.2) + 38
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t * 2.6)
    x = np.tanh(2.8 * x) * 0.75
    return x + 0.2 * _lowpass(_noise(len(t), 3), 3) * np.exp(-t * 30)


def alarm(d=1.6):
    t = _t(d)
    sq = np.sign(np.sin(2 * np.pi * 2950 * t)) * 0.18
    gate = ((t % 0.5) < 0.32).astype(float)
    return sq * gate * 0.6


def ding(d=1.0):
    t = _t(d)
    return 0.35 * (np.sin(2 * np.pi * 1320 * t) + 0.4 * np.sin(2 * np.pi * 2640 * t)) * np.exp(-t * 4)


def scratch(d=0.5):
    t = _t(d)
    f = 300 + 1400 * np.abs(np.sin(2 * np.pi * 3 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return 0.25 * np.sign(np.sin(ph)) * np.exp(-t * 3) + 0.1 * _noise(len(t), 5) * np.exp(-t * 5)


def tick(d=0.12):
    t = _t(d)
    return 0.4 * _noise(len(t), 6) * np.exp(-t * 160)


def ticktock(d=1.0):
    out = np.zeros(int(SR * d))
    for i, at in enumerate(np.arange(0, d - 0.1, 0.5)):
        tk = tick() * (1 if i % 2 == 0 else 0.6)
        s = int(at * SR)
        out[s:s + len(tk)] += tk[: len(out) - s]
    return out


def bell(d=1.2):
    t = _t(d)
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((880, 0.5), (1760, 0.25), (2637, 0.15), (3520, 0.08)))
    return 0.35 * x * np.exp(-t * 3.5)


def crackle(d=1.2, seed=7):
    t = _t(d)
    out = np.zeros(len(t))
    rng = np.random.default_rng(seed)
    for _ in range(int(60 * d)):
        i = rng.integers(0, len(t) - 400)
        out[i:i + 400] += rng.standard_normal(400) * np.exp(-np.arange(400) / 40) * rng.uniform(0.3, 1)
    return 0.5 * out * np.exp(-t * 1.5)


def firework(d=2.0):
    """Knal + knetterende staart."""
    t = _t(d)
    x = np.zeros(len(t))
    b = boom(1.0) * 0.8
    x[: len(b)] += b
    n = _noise(int(0.08 * SR), 9) * np.exp(-np.arange(int(0.08 * SR)) / SR * 40)
    x[: len(n)] += n
    c = crackle(1.3)
    s = int(0.35 * SR)
    x[s:s + len(c)] += c[: len(x) - s]
    return x


def fizz(d=1.0):
    t = _t(d)
    n = _noise(len(t), 11)
    hi = n - _lowpass(n, 3)
    flutter = 0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)
    return 0.4 * hi * flutter * np.minimum(1, t * 20)


def launch(d=0.9):
    t = _t(d)
    n = _noise(len(t), 12)
    env = np.minimum(1, t * 30) * np.exp(-t * 2.5)
    lo = _lowpass(n, int(3 + 25 * (1 - t[-1])))
    return 0.6 * env * (lo * 2 + (n - _lowpass(n, 3)) * np.linspace(1, 0.2, len(t)))


def buzz(d=0.9):
    """Telefoon die trilt op tafel: twee korte brom-stoten."""
    t = _t(d)
    gate = (((t > 0.0) & (t < 0.32)) | ((t > 0.48) & (t < 0.8))).astype(float)
    gate = _lowpass(gate, 300)
    hum = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.5 + np.sin(2 * np.pi * 300 * t) * 0.3
    rattle = _lowpass(_noise(len(t), 21), 3) * 0.35 * (np.sin(2 * np.pi * 37 * t) > 0)
    return 0.6 * gate * (hum + rattle)


def ring(d=1.8):
    """Eigen beltoontje: vier oplopende tonen, twee keer."""
    t = _t(d)
    out = np.zeros(len(t))
    notes = (784, 988, 1175, 1568)
    for rep in range(2):
        for i, f in enumerate(notes):
            s = int((rep * 0.9 + i * 0.13) * SR)
            n = int(0.12 * SR)
            tt = np.arange(n) / SR
            tone = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)) * np.exp(-tt * 14)
            out[s:s + n] += tone[: max(0, len(out) - s)]
    return 0.4 * out


def hangup(d=1.2):
    """Gesprek beëindigd: tuut, tuut, tuut."""
    t = _t(d)
    gate = ((t % 0.4) < 0.22).astype(float)
    gate = _lowpass(gate, 120)
    return 0.3 * gate * np.sin(2 * np.pi * 425 * t)


def toeter(d=0.7):
    """Autoclaxon: twee tonen tegelijk, kort en fel."""
    t = _t(d)
    gate = _lowpass(((t > 0.02) & (t < 0.6)).astype(float), 200)
    x = np.sign(np.sin(2 * np.pi * 415 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 523 * t)) * 0.5
    return 0.35 * gate * _lowpass(x, 6)


def kots(d=0.9):
    """Kotsgeluid: een natte gorgel (lage toon die zakt) en daarna een plens."""
    t = _t(d)
    f = 140 * np.exp(-t * 1.5) + 70
    ph = 2 * np.pi * np.cumsum(f) / SR
    gurgle = np.sin(ph) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 23 * t)))
    g_env = np.clip(t / 0.05, 0, 1) * np.exp(-t * 3.5) * (t < 0.55)
    n = _noise(len(t), 9)
    splash = _lowpass(n, 5) - _lowpass(n, 40)
    s_env = np.where(t > 0.38, np.exp(-(t - 0.38) * 9), 0) * np.clip((t - 0.38) / 0.01, 0, 1)
    return 0.45 * _lowpass(gurgle, 12) * g_env + 0.9 * splash * s_env


def afslaan(d=1.1):
    """Motor die afslaat: steeds tragere ploffen die wegsterven."""
    t = _t(d)
    out = np.zeros(len(t))
    at, gap, k = 0.0, 0.09, 0
    while at < d - 0.12:
        i = int(at * SR)
        m = int(0.08 * SR)
        tt = np.arange(m) / SR
        puf = (np.sin(2 * np.pi * 55 * tt) + 0.4 * _lowpass(_noise(m, 30 + k), 5)) * np.exp(-tt * 40)
        out[i:i + m] += puf[: len(out) - i] * (1 - at / d)
        at += gap
        gap *= 1.25
        k += 1
    return 0.8 * out


def boe(d=1.6):
    """Koe die loeit: lage zaagtand die aanzwelt, iets omhoog gaat en wegzakt, door een 'oe'-filter."""
    t = _t(d)
    f = 92 + 42 * np.sin(np.pi * np.clip(t / 1.35, 0, 1)) ** 1.3 - 8 * t + 2.5 * np.sin(2 * np.pi * 5.5 * t)
    ph = np.cumsum(f) / SR
    saw = 2 * (ph % 1) - 1
    voice = 0.7 * _lowpass(saw, 45) + 0.3 * _lowpass(saw, 14)
    adem = _lowpass(_noise(len(t), 12), 30) * 0.15
    env = np.clip(t / 0.18, 0, 1) * np.clip((1.45 - t) / 0.3, 0, 1)
    return 0.7 * (voice + adem) * env


def plets(d=0.5):
    """Natte plets (in de koeienvlaai)."""
    t = _t(d)
    n = _noise(len(t), 21)
    nat = _lowpass(n, 6) - _lowpass(n, 60)
    low = np.sin(2 * np.pi * 70 * t) * np.exp(-t * 18)
    return 0.8 * nat * np.exp(-t * 11) + 0.6 * low


def klik(d=0.35):
    """Fototoestel: korte mechanische klik plus het oplaadpiepje van de flits."""
    t = _t(d)
    out = np.zeros(len(t))
    for at, amp in ((0.0, 1.0), (0.045, 0.7)):
        i = int(at * SR)
        m = int(0.02 * SR)
        out[i:i + m] += amp * _noise(m, 11 + i) * np.exp(-np.arange(m) / SR * 260)
    f = 2400 + 1800 * t / d
    out += 0.12 * np.sin(2 * np.pi * np.cumsum(f) / SR) * (t > 0.08) * np.exp(-(t - 0.08) * 8)
    return 0.6 * out


def smak(d=0.3):
    """Natte zoen: zuigend ploppie."""
    t = _t(d)
    f = 420 * np.exp(-t * 18) + 160
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 26)
    lip = _lowpass(_noise(len(t), 5), 3) * np.exp(-t * 60) * 0.5
    return 0.6 * (body + lip)


def juich(d=1.8):
    """Juichende menigte (aftellen, nieuwjaar)."""
    t = _t(d)
    rng = np.random.default_rng(9)
    out = 0.5 * _lowpass(rng.standard_normal(len(t)), 9)
    for k in range(18):  # losse stemmen: 'woo' met een stijgende toon
        f0 = rng.uniform(220, 520)
        st = rng.uniform(0, 0.5)
        f = f0 * (1 + 0.35 * np.clip((t - st) / 0.4, 0, 1))
        env = np.clip((t - st) / 0.08, 0, 1) * np.exp(-np.clip(t - st - 0.5, 0, None) * 2.2)
        out += 0.12 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env * (1 + 0.3 * np.sin(2 * np.pi * 6 * t + k))
    return 0.5 * out * np.minimum(1, t / 0.15) * np.minimum(1, (d - t) / 0.4)


def tril(d=0.8):
    """Telefoon die trilt op tafel (twee keer)."""
    t = _t(d)
    gate = ((t % 0.4) < 0.25).astype(float)
    return 0.55 * np.sign(np.sin(2 * np.pi * 150 * t)) * _lowpass(gate, 200) * 0.6 * (0.6 + 0.4 * np.sin(2 * np.pi * 12 * t))


def piep(d=0.5):
    """Rubber dat piept (een schoenzool, of vlees dat geen vlees is): twee korte piepjes."""
    t = _t(d)
    out = np.zeros(len(t))
    for st, f0 in ((0.0, 1150), (0.24, 1350)):
        tt = t - st
        on = (tt >= 0) & (tt < 0.17)
        f = f0 + 260 * np.sin(np.pi * np.clip(tt, 0, 0.17) / 0.17) + 40 * np.sin(2 * np.pi * 38 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        env = np.sin(np.pi * np.clip(tt, 0, 0.17) / 0.17) * on
        out += (np.sin(ph) + 0.3 * np.sin(2 * ph)) * env
    return 0.5 * out


def kauw(d=0.4):
    """Kauwen op iets taais: één natte, rubberachtige knauw (zet er per 'kauwt' één neer)."""
    t = _t(d)
    out = np.zeros(len(t))
    rng = np.random.default_rng(12)
    for st in (0.0,):
        tt = t - st
        on = (tt >= 0) & (tt < 0.3)
        env = np.sin(np.pi * np.clip(tt, 0, 0.3) / 0.3) * on
        f = 140 + 60 * np.sin(np.pi * np.clip(tt, 0, 0.3) / 0.3)
        body = np.sin(2 * np.pi * np.cumsum(f) / SR)
        squish = _lowpass(rng.standard_normal(len(t)), 6)
        out += env * (0.6 * body + 0.7 * squish)
    return 0.6 * out


def pan(d=0.7):
    """Klap op een koekenpan: valse metalen boventonen, twee keer kort na elkaar."""
    t = _t(d)
    def klap(t0, f0):
        u = np.clip(t - t0, 0, None)
        x = sum(a * np.sin(2 * np.pi * f0 * m * u) * np.exp(-u * k) for m, a, k in ((1, 0.5, 9), (2.76, 0.4, 12), (5.4, 0.25, 18), (8.93, 0.12, 26)))
        return x * (t >= t0)
    return 0.4 * (klap(0, 520) + klap(0.22, 560))


LIB = {f.__name__: f for f in (whoosh, pop, crack, thud, boom, alarm, ding, scratch, tick, ticktock, bell, crackle, firework, fizz, launch, buzz, ring, hangup, toeter, afslaan, kots, boe, plets, klik, smak, juich, tril, piep, kauw, pan)}


def get(name):
    x = LIB[name]()
    peak = np.max(np.abs(x)) or 1
    return x / peak * 0.8
