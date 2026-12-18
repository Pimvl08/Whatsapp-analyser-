"""Gratis Nederlandse voice-over via Microsoft Edge neural voices (edge-tts).

Per zin een los audiobestand + tijdstip per woord, zodat ondertitels en
camerawissels precies op de stem vallen. Resultaten worden gecachet.

Stemmen (gratis): nl-NL-MaartenNeural (man), nl-NL-FennaNeural, nl-NL-ColetteNeural (vrouw),
nl-BE-ArnaudNeural, nl-BE-DenaNeural (Vlaams).

Met `intonation` (bijv. 1.5) wordt de zinsmelodie achteraf uitvergroot, zodat de stem
minder vlak klinkt. Dat gebeurt lokaal met Praat (praat-parselmouth), ook gratis.
"""
import asyncio, hashlib, json, os, random, shutil, subprocess, threading, time

import edge_tts

SR = 44100
_PRAAT = threading.Lock()  # Praat is niet thread-safe


async def _synth(text, voice, rate, pitch, volume):
    c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume, boundary="WordBoundary")
    audio = bytearray()
    words = []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"w": ch["text"], "t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7})
    return bytes(audio), words


def expand_intonation(src, dst, amount=1.5):
    """Maakt de zinsmelodie groter: hoge tonen hoger, lage iets lager (Praat PSOLA).

    amount 1.0 = origineel. 1.5 = duidelijk levendiger. De lengte van de zin verandert niet,
    dus de woordtijden voor de ondertitels blijven kloppen.
    """
    try:
        import numpy as np
        import parselmouth
        from parselmouth.praat import call
    except ImportError:  # zonder praat-parselmouth: originele stem
        shutil.copyfile(src, dst)
        return
    snd = parselmouth.Sound(src)
    man = call(snd, "To Manipulation", 0.01, 60, 450)
    pt = call(man, "Extract pitch tier")
    n = call(pt, "Get number of points")
    if n < 5:
        shutil.copyfile(src, dst)
        return
    f = np.array([call(pt, "Get value at index", i + 1) for i in range(n)])
    med = float(np.median(f))
    up, down = amount, 1 + (amount - 1) * 0.45   # vooral omhoog uitvergroten: klinkt enthousiaster
    call(pt, "Formula", f"min(430, max(60, if self > {med} then {med} * (self/{med})^{up} "
                        f"else {med} * (self/{med})^{down} fi))")
    call([pt, man], "Replace pitch tier")
    call(man, "Get resynthesis (overlap-add)").save(dst, "WAV")


def speak(text, voice="nl-NL-MaartenNeural", rate="+0%", pitch="+0Hz", volume="+0%", cache_dir="cache/tts",
          intonation=1.0):
    """Geeft (wav_pad, woorden, duur) terug. Woordtijden zijn relatief t.o.v. het begin van de (getrimde) wav."""
    wav, words, dur = _speak(text, voice, rate, pitch, volume, cache_dir)
    if abs(float(intonation) - 1.0) < 1e-3:
        return wav, words, dur
    out = wav[:-4] + f"_i{float(intonation):.2f}.wav"
    if not os.path.exists(out):
        with _PRAAT:
            expand_intonation(wav, out + ".tmp.wav", float(intonation))
        os.replace(out + ".tmp.wav", out)
    return out, words, dur


def _speak(text, voice, rate, pitch, volume, cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    key = hashlib.sha1(json.dumps([text, voice, rate, pitch, volume]).encode()).hexdigest()[:16]
    base = os.path.join(cache_dir, key)
    if os.path.exists(base + ".json") and os.path.exists(base + ".wav"):
        meta = json.load(open(base + ".json"))
        return base + ".wav", meta["words"], meta["dur"]
    last = None
    for attempt in range(8):
        try:
            audio, words = asyncio.run(_synth(text, voice, rate, pitch, volume))
            if audio:
                break
        except Exception as e:  # dienst is soms even kribbig: opnieuw proberen
            last = e
        time.sleep(3 + attempt * 4 + random.random() * 2)
    else:
        raise RuntimeError(f"TTS mislukt voor {text!r}: {last}")
    open(base + ".mp3", "wb").write(audio)
    # trim stilte voor het eerste en na het laatste woord
    start = max(0.0, (words[0]["t"] - 0.04) if words else 0.0)
    end = (words[-1]["t"] + words[-1]["d"] + 0.12) if words else None
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", base + ".mp3", "-ss", f"{start:.3f}"]
    if end:
        cmd += ["-to", f"{end:.3f}"]
    cmd += ["-ac", "1", "-ar", str(SR), base + ".wav"]
    subprocess.run(cmd, check=True)
    for w in words:
        w["t"] = round(w["t"] - start, 3)
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", base + ".wav"],
                         capture_output=True, text=True, check=True)
    dur = float(out.stdout.strip())
    json.dump({"text": text, "voice": voice, "words": words, "dur": dur}, open(base + ".json", "w"), ensure_ascii=False)
    return base + ".wav", words, dur


if __name__ == "__main__":
    import sys
    print(speak(" ".join(sys.argv[1:]) or "Test, één twee drie."))
