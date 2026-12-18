# TikTok-studio: low-poly 3D-verhaaltjes, 100% gratis

Script erin, kant-en-klare TikTok-video eruit (1080x1920, 30 fps, ondertitels per woord, geluidseffecten).

| Onderdeel | Tool | Kosten |
|---|---|---|
| Voice-over | Microsoft Edge neural voices via `edge-tts` (Nederlands: Maarten, Fenna, Colette) | gratis |
| 3D-beelden | Blender 4.5 (Cycles), alle poppetjes en decors worden uit blokjes opgebouwd | gratis |
| Ondertitels | Anton + Montserrat (Google Fonts, OFL-licentie) | gratis |
| Geluidseffecten | zelf gesynthetiseerd in `studio/sfx.py` | gratis |
| Montage | Python + ffmpeg | gratis |

Geen ElevenLabs en geen abonnementen nodig.

## Mappen

```
afleveringen/   scripts (.yaml), één per video
studio/         de motor: make_video.py, blender_kit.py (3D), tts.py (stem), sfx.py (geluid)
assets/fonts/   lettertypes
output/         eindvideo's, covers en posttekst
cache/          stem en renders (wordt hergebruikt, veilig om te wissen)
GROEIPLAN.md    strategie, postschema en ideeën
```

## Installeren (Mac)

```bash
brew install ffmpeg python
# Blender: download gratis van https://www.blender.org/download/ (versie 4.5 LTS)
cd tiktok-studio
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Staat Blender ergens anders dan `/Applications/Blender.app`? Zet dan `export BLENDER=/pad/naar/blender`.

## Een video maken

```bash
# snelle check (lage kwaliteit, ~3 min): klopt het verhaal, de timing en de camera?
python studio/make_video.py afleveringen/01_kerst_schoonouders.yaml --preview

# alleen de shots als contactsheet bekijken
python studio/make_video.py afleveringen/01_kerst_schoonouders.yaml --preview --stills

# definitieve versie (~15-25 min op een laptop)
python studio/make_video.py afleveringen/01_kerst_schoonouders.yaml
```

Resultaat in `output/`: `<naam>.mp4`, `<naam>_cover.jpg` en `<naam>_post.txt` (bijschrift + hashtags).

Alles wordt gecachet: pas je één zin aan, dan wordt alleen die zin opnieuw ingesproken en alleen die shot opnieuw gerenderd.

## Script schrijven (YAML)

Elke shot is één zin met één beeld:

```yaml
title: "Eerste kerst bij haar ouders"
hook: "POV: je eerste kerst\nbij haar ouders"   # witte tekst bovenin, eerste 2 shots
voice: nl-NL-MaartenNeural
rate: "+8%"                                      # spreektempo

shots:
  - say: "Er kraakt iets. Het is jouw hand."
    set: buiten                    # decor (zie 'sets:' bovenin het script)
    light: night                   # warm | night | studio | alarm | spot
    chars:
      jij: {pos: [0, -0.5], pose: handshake, expr: pain}
    cam: {target: jij, frame: face, yaw: 10}   # frame: xclose | face | bust | full | wide
    move: push                     # push | pull | punch | static | pan_left | pan_right | rise | drop
    shake: kraakt                  # beeld schudt op dit woord
    pop: "KRAK!"                   # grote stripteksttekst
    pop_at: kraakt
    sfx: ["crack@kraakt"]          # whoosh pop crack thud boom alarm ding scratch ticktock bell
                                   # firework crackle fizz launch  (volume: "alarm*0.8")
```

Handige extra's:

- `then: [{at: woord, chars: {jij: {expr: shocked}}}]`: wissel van gezicht of beeld midden in een zin.
- `talk: {who: oma, mouth: shout}`: mond beweegt mee met de stem.
- `voice: nl-NL-FennaNeural` per shot: ander personage aan het woord.
- `snap: woord`: snelle inzoom op een woord (goed voor punchlines).
- `scene: tafel`: herbruikbare opstelling (decor + personages + props), zie `scenes:`.
- `pause: 0.3`: extra stilte na de zin (comic timing).
- `tint: "#FF1E1E"`: knipperend gekleurd licht over het beeld (alarm, politie, disco).
- `flash: true`: witte flits bij de overgang naar deze shot.

**Personages:** `jij`, `vriendin`, `vader`, `moeder`, `oma`, `vriend`, `baas`, `buurman`, `hond`.
Aanpassen per aflevering via `cast:` (bv. `moeder: {hat: santa}`).

**Gezichten (`expr`):** neutral, smile, happy, angry, furious, shocked, scared, nervous, awkward, smug, pain,
sleep, shout, determined, deadpan, side_eye, sad, drunk, blush, wink. Of zelf samenstellen:
`{eyes: wide, brows: angry, mouth: grimace, sweat: true}`.

**Houdingen (`pose`):** idle, hold, hold_up, wave, arms_up, shrug, point, facepalm, cross, handshake, push,
table, hips, panic, tpose, cheers, phone, thinking, fists, reach. Zitten: `sit: true`. Liggen: `lie: true`.

**Props:** wine, beer, table, chair, plate, candle, gourmet, pan, steak, smoke_alarm, smoke, gift, sock,
drawer, clock, tree, lights, phone, door, hand, couch, bed, fridge, sign, snow, box, kroket, picture,
rocket, firework_box, oliebol, bowl, burst, sparks, lighter, sale_sign, champagne, lamp_post.

**Decors (`set: {type: ...}`):** studio (effen achtergrond), room (kamer met vloer, muur, raam, lampjes),
exterior_night (huis met sneeuw), street_night (straat met huizen, lantaarns, vuurwerk).

## Bij het posten

Zie `GROEIPLAN.md`. Kort: trending geluid erbij op 5-10% volume, bijschrift uit `_post.txt`,
label "AI-gegenereerd" aanzetten.
