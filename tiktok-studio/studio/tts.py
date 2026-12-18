"""Gratis Nederlandse voice-over via Microsoft Edge neural voices (edge-tts).

Per zin een los audiobestand + tijdstip per woord, zodat ondertitels en
camerawissels precies op de stem vallen. Resultaten worden gecachet.

Stemmen (gratis): nl-NL-MaartenNeural (man), nl-NL-FennaNeural, nl-NL-ColetteNeural (vrouw),
nl-BE-ArnaudNeural, nl-BE-DenaNeural (Vlaams).
"""
import asyncio, hashlib, json, os, subprocess, time

import edge_tts

SR = 44100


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


def speak(text, voice="nl-NL-MaartenNeural", rate="+0%", pitch="+0Hz", volume="+0%", cache_dir="cache/tts"):
    """Geeft (wav_pad, woorden, duur) terug. Woordtijden zijn relatief t.o.v. het begin van de (getrimde) wav."""
    os.makedirs(cache_dir, exist_ok=True)
    key = hashlib.sha1(json.dumps([text, voice, rate, pitch, volume]).encode()).hexdigest()[:16]
    base = os.path.join(cache_dir, key)
    if os.path.exists(base + ".json") and os.path.exists(base + ".wav"):
        meta = json.load(open(base + ".json"))
        return base + ".wav", meta["words"], meta["dur"]
    last = None
    for attempt in range(6):
        try:
            audio, words = asyncio.run(_synth(text, voice, rate, pitch, volume))
            if audio:
                break
        except Exception as e:  # dienst is soms even kribbig: opnieuw proberen
            last = e
        time.sleep(2 + attempt * 2)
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
