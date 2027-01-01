# Hyperrealistische video's (stijl autoreclame)

1. Foto's: ElevenLabs `gpt-image-2.5-sunburst`, 9:16, 2K (±500 tegoed met voorbeeldfoto, ±275 zonder). Eerst één hoofdfoto,
   daarna alle andere met die foto als voorbeeld (`connect_from`), zodat het onderwerp gelijk blijft. Echte AI-video kost ±14.000 per 5 s:
   alleen na akkoord van de gebruiker.
2. Kopieer `r8/` naar een werkmap buiten git en zet het dieptemodel in `model/d.onnx`. Nodig: `opencv-python-headless`, `onnxruntime`.
3. In die werkmap: `python .../diepte.py`; maak `voice.wav` van `stem.mp3` (`ffmpeg -i stem.mp3 -ac 1 -ar 44100 voice.wav`).
4. `python maak_r8.py WERKMAP still 1 5 10` voor losse beelden, zonder `still` voor de hele video (±2 min op 4 kernen).
   Shots (`S`) en ondertitels (`C`) staan bovenin het script met tijden in seconden.

Feiten R8: 620 pk, 5,2 V10, 0-100 in 3,1 s, 2 stoelen, 112 liter bagageruimte, productie gestopt in 2024 (Audi, Wikipedia).
