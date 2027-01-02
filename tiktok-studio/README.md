# TikTok-studio: low-poly 3D-verhaaltjes

Script erin, kant-en-klare TikTok-video eruit (1080x1920, 30 fps, ondertitels per woord, geluidseffecten).

| Onderdeel | Tool | Kosten |
|---|---|---|
| Voice-over | **ElevenLabs** (`eleven_v4`, verteller "Milan", een rustige jonge stem): het hele verhaal in één opname, met emotie-tags | ±550 tekens-credits per video |
| Voice-over (reserve) | Microsoft Edge neural voices via `edge-tts` (Nederlands: Maarten, Fenna, Colette) | gratis |
| Intonatie | zinsmelodie uitvergroot met Praat (`praat-parselmouth`), per zin een andere stemming | gratis |
| Achtergrondmuziek | zelf gecomponeerd in `studio/music.py` (geen licenties, geen claims) | gratis |
| Chatschermen | eigen ontwerp, getekend met Pillow (`studio/chat.py`) | gratis |
| 3D-beelden | Blender 4.5 (Cycles), alle poppetjes en decors worden uit blokjes opgebouwd | gratis |
| Ondertitels | Anton + Montserrat (Google Fonts, OFL-licentie) | gratis |
| Geluidseffecten | zelf gesynthetiseerd in `studio/sfx.py` | gratis |
| Montage | Python + ffmpeg | gratis |

De rest is gratis. Zonder ElevenLabs werkt alles ook, met de gratis Microsoft-stemmen (zie "Doorvertellen").

## Mappen

```
afleveringen/   scripts (.yaml), één per video
stemmen/        ElevenLabs-opnames per aflevering (.mp3) + de tekst met tags waarmee ze gemaakt zijn (.txt)
studio/         de motor: make_video.py, blender_kit.py (3D), tts.py (stem), sfx.py (geluid),
                music.py (muziek), chat.py (chatschermen)
assets/fonts/   lettertypes
output/         eindvideo's, covers en posttekst
cache/          stem en renders (wordt hergebruikt, veilig om te wissen)
GROEIPLAN.md    strategie, postschema en ideeën
OVERDRACHT.md   alles wat een nieuwe Claude-sessie moet weten (werkwijze, stemmen, valkuilen, status)
tools/          stemcheck.py (takes vergelijken), contactsheet.py (alle beelden per shot), synccheck.py (eindvideo controleren),
                tijdlijn.py (lengte per shot en beeld, markeert beelden > 2,6 s), luidheid.py (dB per 0,1 s, bv. de zucht),
                woorden.py (woorden met tijd, uitspraak checken), alleen_cover.py (alleen de cover opnieuw maken)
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
Cover: `cover: {shot: 16, text: "Ben er over\n5 min", y: 0.64}` (shotnummer telt vanaf 0, `\n` = nieuwe regel,
`y` = hoogte van de bovenkant van de tekst; standaard 0.2 = bovenin, gebruik 0.5). Heeft de shot `then:`-wissels, dan is de cover het laatste beeld;
kies een ander met `variant: 0` (het eerste beeld).

Alles wordt gecachet: pas je één zin aan, dan wordt alleen die zin opnieuw ingesproken en alleen die shot opnieuw gerenderd.

## Script schrijven (YAML)

Elke shot is één zin met één beeld:

```yaml
title: "Eerste kerst bij haar ouders"
hook: "POV: je eerste kerst\nbij haar ouders"   # witte tekst bovenin, eerste 2 shots
voice: nl-NL-MaartenNeural
rate: "+8%"                                      # spreektempo
intonatie: 1.6                                   # 1.0 = vlak, 1.6 = levendig (standaard), 2.0 = heel druk
music: xmas                                      # playful | sneaky | chill | xmas  (of een eigen .mp3)
music_db: -20                                    # muziek t.o.v. de stem (-20 = licht op de achtergrond)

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
    sfx: ["crack@kraakt"]          # whoosh pop crack thud boom alarm ding scratch ticktock bell toeter afslaan kots piep kauw
                                   # boe plets klik (fototoestel) smak (zoen) juich (publiek) tril (telefoon) fizz
                                   # boe (koe die loeit) plets (natte plets)
                                   # firework crackle fizz launch  (volume: "alarm*0.8")
```

### De stem uit ElevenLabs (`stemmen:`): standaard voor nieuwe afleveringen

De verteller vertelt het **hele verhaal in één opname**, zodat de emotie doorloopt. Zo maak je een aflevering:

1. Schrijf het script (de `say:`-teksten zijn ook de ondertitels).
2. Schrijf dezelfde tekst als één lap voor ElevenLabs, met tags voor de emotie: `[casually]`, `[mischievously]`,
   `[laughs softly]`, `[whispers]`, `[nervous]`, `[sarcastic]`, `[sighs]`, `[pause]` en `…` voor spanning.
   Geen `[excited]`/`[shouting]` voor de verteller: hij is een tiener die het droog vertelt, niet vrolijk of hard.
   Model `eleven_v4`, stem *Milan – AI-Match.nl – Young Men* (vanaf aflevering 5; aflevering 4 is nog Daan). Zet de tekst in `stemmen/<aflevering>/verteller.txt`.
   Andere personages: vriendin = *Noa*, scharrel Karin = *Lieke – Bright and upbeat*, oma = *Johanna*, ex = *Roos*.
   Vanaf aflevering 10 een tweede verteller: *Rachid – Vibrant* (chagrijnig, vloekt alsof hij het meent).
   Examinator Gerard = *John*; in aflevering 11 en 12 vader = *Ridge*, moeder = *Julia*, zusje = *Esmee*.
   Wordt een take te lang (veel pauzes), versnel hem dan licht: `ffmpeg -i take.mp3 -filter:a atempo=1.1 verteller.mp3`.
   Belscherm in een shot: `chat: {call: ringing|active|ended, name: "Karin 😘", avatar: "#D9467A"}`.
3. Praat een ander personage (oma, de ex)? Maak daarvoor een aparte opname met een eigen stem, en laat in de
   tekst van de verteller op die plek een `[long pause]` staan.
4. Zet de mp3's in `stemmen/<aflevering>/` en verwijs ernaar bovenin het script:

```yaml
stemmen:
  verteller: stemmen/05_oma_80/verteller.mp3
  oma: stemmen/05_oma_80/oma.mp3
shots:
  - say: "zaterdagavond, kroeg, de boys,"     # zonder stem: = verteller
  - say: "Jongen, jij hebt een kater, hè?"
    stem: oma
```

De studio legt de opname met Whisper op de tekst, knipt hem per shot op de stilste plekken en laat de
natuurlijke pauzes staan. Stiltes langer dan 0,7 s worden ingekort (`max_stilte`); daar komt de zin van het
andere personage tussen. Extra stilte na een shot: `pause: 0.3`.

### Doorvertellen (`flow: true`): de gratis verteller (reserve)

Zet `flow: true` bovenin het script en schrijf zoals een verteller praat: korte zinnetjes aan elkaar met
komma's, af en toe één los woord als klap. De studio leest dan niet meer zin voor zin voor, maar vertelt door:

- zinnetjes binnen een shot gaan in één adem, vlot (`narrator_rate`, standaard 26) en iets lager dan normaal
  (`narrator_pitch` -8 en `narrator_shift` -2 halve toon). Te zwaar? Zet `narrator_shift: 0`;
- bij een komma midden in de zin loopt de toon op, zodat je wacht op het vervolg (`komma_stijging`, standaard 5);
- één los woord aan het eind van een shot ("even.", "Bijna.", "Tering.") wordt een grapwoord: trager en
  lager (`punch_rate` 8, `punch_pitch` -16), met een korte stilte ervoor;
- de stem klinkt helder en naar voren (`stemkleur: helder`, standaard bij `flow`; `warm` = voller);
- na "je zegt:" speelt de verteller de zin na, met een hogere, levendigere toon;
- de pauzes zijn kort, zoals bij echte TikTok-vertellers (komma ±0,03 s, punt ±0,16 s, vóór een grapwoord meer).

```yaml
flow: true
shots:
  - say: "eerste shotje, makkelijk, tweede shotje, derde fucking shotje, tering,"
  - say: "je zegt: nee oma, ik ben gewoon moe,"
  - say: "je haalt het, bijna."
  - say: "Je ruikt als een snackbar!"
    voice: nl-NL-FennaNeural       # oma, vriendin: een vrouwenstem die de verteller onderbreekt
    pitch: "-12Hz"
```

Handige extra's:

- `then: [{at: woord, chars: {jij: {expr: shocked}}}]`: wissel van gezicht of beeld midden in een zin.
  Ook naar een andere scène: `then: [{at: brommer, scene: flash, chars: {kevin: {...}}}]` (nieuwe personages
  krijgen dan gewoon hun uiterlijk uit `cast:`; `set: naam` en `extra_props` werken ook in een wissel).
- `aanloop: 1.0` op de eerste shot: laat een zucht of ademhaling vóór het eerste woord staan (standaard 0,12 s).
  Gebruikt bij "[sighs heavily] Het is weer zover." in aflevering 13 en 14. Werkt ook op een latere shot,
  zoals de slotzin "Het is weer zover." (ep 21 en 22): de zucht ervoor wordt dan niet weggeknipt.
  Komt het woord vaker voor, kies dan met `#`: `at: nog#2` is het tweede "nog" (werkt ook in `sfx: ["whoosh@nog#2"]`).
  Een `cam:` in `then` wordt samengevoegd met de camera van de shot. Heeft die een `dist`, geef de nieuwe camera
  met `frame:` dan ook een eigen `dist` (face 1.75, bust 2.7, xclose 1.05), anders blijft hij ver weg.
- `cut: true`: zin geschrapt. De tekst blijft nodig om de opname goed te knippen, maar de shot (en dat stuk
  stem) komt niet in de video. Handig als een aflevering te lang is zonder opnieuw in te spreken.
- `talk: {who: oma, mouth: shout}`: mond beweegt mee met de stem.
- `voice: nl-NL-FennaNeural` per shot: ander personage aan het woord.
- `snap: woord`: snelle inzoom op een woord (goed voor punchlines).
- `focus: [0.5, 0.3]`: zoom naar dit punt in beeld (0-1, links-boven = 0,0) in plaats van naar het midden.
- `scene: tafel`: herbruikbare opstelling (decor + personages + props), zie `scenes:`.
- `pause: 0.3`: extra stilte na de zin (comic timing).
- `mood: deadpan`: stemming van de zin. hype, deadpan, question, whisper, shout, sad, fast, tense.
  Zonder `mood` kiest de studio zelf: `!` = hype, `?` = vraag, één of twee woorden ("Tering.") = droog,
  en verder wisselt het tempo en de toonhoogte per zin, zodat de stem niet vlak klinkt.
- `intonatie: 2.0` per shot: deze zin extra veel melodie.
- `chat: {...}`: in plaats van een 3D-beeld een chatscherm (zie `studio/chat.py` voor alle opties:
  berichten, groepsapp, filmpje, foto (`foto: sneeuw` = een straat onder de sneeuw; `foto: "afleveringen/beelden/x.jpg"`
  = een echt plaatje, bv. een beeld uit de video zelf, met `foto_y` (0-1) voor welk stuk je ziet), "Gelezen", typ-puntjes,
  tekst in het invoerveld). Werkt ook met `then:`. Wordt het plaatje later vervangen, dan tekent de chat zichzelf opnieuw. `{info: "Papa heeft de groep verlaten"}` = grijze
  systeemregel in het midden.
- `hud: "OMA\nADVOCAATJE NR. 7"`: beeld door de slimme bril (groene hoeken, REC, label per regel); `hud_live: "41.382 KIJKERS"` = live (ep 29).
- `tint: "#FF1E1E"`: knipperend gekleurd licht over het beeld (alarm, politie, disco).
- `flash: true`: witte flits bij de overgang naar deze shot.

**Personages:** `jij`, `vriendin`, `vader`, `moeder`, `oma`, `vriend`, `vriend2`, `broertje`, `tante`, `baas`,
`buurman`, `hond` (kersttruitje: `trui: "#C8202A"`). Aanpassen per aflevering via `cast:` (bv. `moeder: {hat: santa}`). Een nieuw personage op basis
van een bestaand: `cast: {daan: {preset: vriend, top: "#2D5BA8", hat: party}}`. Hoeden: santa, party, cap,
muts (`hat_color`, `pompon: "#E8459A"`). Skibril op de muts: `skibril: true`.

**Gezichten (`expr`):** neutral, smile, happy, angry, furious, shocked, scared, nervous, awkward, smug, pain,
sleep, shout, determined, deadpan, side_eye, sad, drunk, blush, wink, sick (groen, misselijk), hungover (wallen),
love. Of zelf samenstellen: `{eyes: wide, brows: angry, mouth: grimace, sweat: true, bags: true, green: true}`.

**Houdingen (`pose`):** idle, hold, hold_up, wave, arms_up, shrug, point, facepalm, cross, handshake, push,
table, hips, panic, tpose, cheers, phone (bellen), text (op je telefoon kijken), thinking, fists, reach.
Zitten: `sit: true`. Liggen: `lie: true` (pos = voeten, hoofd ligt richting +y). Zonnebril: `glasses: "#111111", shades: true`. Hoofd kantelen: `head: [14, 0, 0]` (omlaag kijken).
Nekkraag: `nekkraag: true`. Pleister op het voorhoofd: `pleister: true`.
Korte broek met witte sokken: `korte_broek: true`. Ski's aan je voeten: `ski_aan: true` (`ski_kleur`);
ligt het personage (`lie: true`), dan steken de ski's omhoog. Skistokken in de handen: `stokken: true`.
Voorover leunen: `lean: 20`. Een personage weghalen in een `then:`: `chars: {rij3: null}`.
Kleding: `top_style: overhemd` (kraag en knoopjes) en `top_style: jas` (gewatteerde winterjas met rits).
Tekst op de trui: `trui_tekst: "KEVIN"` (`tekst_kleur`, `tekst_grootte`, `tekst_z`), met `glitter: true` erbij.
Pak (`top_style: suit`, zoals `baas`): `tie` = kleur van de das, `tie_len: 0.62` = lange das tot over de broek.
Kapsel `hair_style: kuif` = hoge geföhnde kuif die over het voorhoofd zwiept (de Trump-karikatuur in ep 21).
Kapsel `hair_style: stekels` = blond stekelhaar van negen blokjes (Gordon in ep 24).
Koksbuis: `top_style: kok` = witte dubbele rij zwarte knopen en een staande kraag (Gordon en "chef oma" in ep 24).
Tranen: `expr: {eyes: closed, brows: worried, mouth: grimace, tranen: true}` = een blauw straaltje onder elk oog.
Helm: `hat: helm` (`hat_color`, met `skibril: true`). Snowboard onder de voeten: `snowboard_aan: true` (`board_kleur`).
Drie dikke rugbeschermers om: `beschermers: true` (het beste met `pose: tpose`, ep 25).
Verkleed als vuurpijl: `vuurpijl: true` met `hat: raket`. Agent: `hat: politie` (ep 27).
Overvaller: `hat: bivak` met `hair_style: geen` (ep 26). Slimme bril: `slimme_bril: true`, of `live` = rood lampje (ep 29).
Props uit ep 26-29: `geldzak`, `stoplicht` (`aan`), `hoorn`, `telefoon` (`hoorn: false`), `krant` (`nummer`), `frituurpan`,
`warmtepomp`, `robot` (`bol: true`), `schuur` (`kapot: true`). `gezinsauto` met `richting: true` = richtingaanwijzer aan; `burst` met `glow: 1.6` = gekleurd vuurwerk.
Props uit ep 30-31: `kleurboek` (rechtop met de kaft; `open: true` = plat opengeslagen met `plaat: plaat_leeg|plaat_half|plaat_klaar|pip_leeg|pip_klaar|pip_fout`, `w`),
`kleurplaat` (los vel, zelfde `plaat`), `stift` (`color`, `dop`; vasthouden aan tafel met `hold: {type: stift, scale: 1.5, at: [0, 0.06, -0.1]}`),
`stiften` (`n`, `r`), `kartondoos` (`text`, `inhoud: telefoons|stiften`, `n`), `brein` (`aan: 1` = gloeiend plekje), `koekenpan` (`kleng: true` = strepen eromheen; geluid `pan`), `eiland`, `blik` (bonen), `blikkentoren` (`rijen`, `om: true` = omgevallen, `n`), `komkommers` (krat, `w`), `sleutelbos` (`n`), `broodtrommel` (`text`), set `type: winkel` (supermarkt met schappen; `bord`, `seed`, `wall`),
`hersenscanner` (patiënt: `lie: true, rot: 180`, 0,22 vóór de scanner op hoogte 0.72). Bij een personage: `hoofdlamp: true`, `vlekken: true` (stift op de vingers).
Plaatjes staan in `afleveringen/beelden/`; in de studio zet `plaatje()` ze op een vlak.
Gezinsauto: `les: 1` (lesbord), `deuk: true`, `politie: 1` (strepen en zwaailicht). Prop `sterretje`: los naast de hand zetten met `pos`, dan zie je de vonken goed.
Gouden ketting: `ketting: true`. Enkelband met groen lampje: `enkelband: true`. Adem in de kou: `adem: true`.

**Props:** wine, beer, table, chair, plate, candle, gourmet, pan, steak, smoke_alarm, smoke, gift, sock,
drawer, clock, tree, lights, phone, door, hand, couch, bed, fridge, sign, snow, box, kroket, picture,
rocket, firework_box, oliebol, bowl, burst, sparks, lighter, sale_sign, champagne, lamp_post, kapsalon,
shot_glass, confetti, balloon, disco_ball, toilet, stink, tv (`tekst` = tekst of lijst regels in een rode
nieuwsbalk, `balk`, `size`, `ink`), popcorn, fiets (`basket`, `streamers`,
`zijwieltjes`), wieltje, slot, scootmobiel (rijdt naar +x; bestuurder `sit: true`, `rot: 90`, achterop staan
op z 0.33), shelf (supermarktschap), pak, taart, tumbleweed, speedlines (vaartstrepen achter iets dat
naar +x gaat), auto (rijdt naar +x; `les: true` = lesauto met bord, `sport: true`, `deuk: true`,
`wissers: 0..90` (0 = in rust), `color`; bestuurder `pos: [x-0.15, y+0.32, 0]`, `sit: true`, `rot: 90`,
bijrijder op y-0.32), vuilniswagen, klembord (`text`, `streep: true` = doorgestreept), zon,
gezinsauto (stationwagen, rijdt naar +x; `skibox: true|open`, `bagage`, `binnenlicht: 35` = lampje binnen
voor nachtshots, `voorstoelen: false` / `ramen: false` om er van voren of opzij in te filmen, `knipper: true`
= alarmlichten, `achterlicht`; voorin: bestuurder `pos: [-0.15, 0.32, 0]`, bijrijder y -0.32; achterbank op
x -1.2), koelbox (`gordel: true` = riem met gesp aan de -y-kant, `open: true` = ijs en melkpak erin),
melkpak (`band`, `giet: true` = witte straal naar beneden), ijsblokjes (`n`, `r`, `seed`), melkplas (`n`,
`size`, `seed`), weidehek (`w`, `color`, `kapot: true` = gat met wegvliegende planken), ski (paar ski's met stokken; schuin tegen de muur met `rot: [-10, 0, 0]`), kots (straal
van `pos` naar `naar` [dx, dy, dz] met `boog`, `n` blobs en een `plens` aan het eind; `naar: [0, 0, 0]` =
alleen een plens), kaart (wegenkaart, vasthouden met `pose: hold_up`), koe (kop naar +x, met koebel;
`bel: false`, `seed` voor andere vlekken), vlaai (koeienvlaai), sneeuwhoop (vies hoopje sneeuw),
sneeuwpop (`scale`, `color: "#8A7560"` = bruin, `muts: false`, `gesmolten: true` = plasje met wortel en muts),
accordeon (vasthouden met `pose: table`), regen (regenstrepen in een blok van 6 x 6 m),
kalkoen (op een schaal, poten naar +x; `poten: 2|1|0`; `loopt: true` = zonder schaal, op twee gele pootjes, zet hem
dan op z ≈ 0.42 x scale boven de vloer of het tafelblad; `color: "#E8A592"` = rauw), kalkoenpoot (los, bot naar +x), hart (rood hartje,
`r`), naamkaartje (`text`, `hart: false`), jus (juskom), mes (lemmet naar +x), wijnglas (`vol: 0..1`,
`spat: true` = wijn spat eruit), fototoestel (lens naar -y; `flits: true`), brommer (rijdt naar +x; `color`,
`streep`; berijder `sit: true`, `rot: 90`, z ±0.04), munten (hoopje consumptiemunten, `n`), bar (tap met
bierglazen langs x, klanten aan de -y-kant; `w`), urinoir (rij urinoirs tegen een betegelde muur op y = 0;
`n`, `tussen`, `muur: false` = zonder muur, voor een shot vanuit het urinoir), dranghek (`n` hekken langs x),
buffet (lopend buffet langs x, gasten aan de -y-kant; `w`, `bakken: [kaas, schnitzel, aardappel, mousse, jus,
broodjes, friet, erwten, worst, kool]`, vlaggetjes met de naam (`namen: {mousse: "JUS"}` om ze om te wisselen,
`vlaggen: false`), warmtelampen (`lampen: false`); mousse en jus zien er hetzelfde uit), kaasplak (plastic kaas,
`n` = stapel), vlaggetje (prikker met `text`), schnitzel (`hap: true`, `vlag: "SCHNITZEL"`, `zool: true` = een
schoenzool met paneermeel), mousse (coupe; `jus: true` = glanzend, `toef: false`, `lepel: true`), lepel (`vol` =
kleur van wat erop ligt), broodje (`beleg: kaas|schnitzel|zool`), bordstapel (`n`).
kaaswiel (hele kaas met korst en gaatjes; `r`, `korst`, `color`), koekoeksklok (houten klok, wijzerplaat naar -y;
`vogel: true` = het gele vogeltje springt eruit), vrachtwagen (cabine + oplegger van 6,2 m, rijdt richting +x;
`cab`, `color`), zaag (handzaag, blad langs +x; `color`), paal (rood-witte parkeerpaal; `h`, `scheef` = graden
schuin na een botsing), kruk (krukje; `h`, `color`), kerstbal (`r`, `color`), boeken (stapel van `n` boeken),
theedoek (geruit, hangt naar beneden; vasthouden met `hold: {type: theedoek, scale: 1.1}`), garnaal (rauw = grijs,
`color` voor gaar), pizzadoos (`text`, `open: true` = met pizza), vlammen (`size`, `n`).
muur (bakstenen muurtje; `w`, `rijen`, `dikte`, `color`, `ring: true` = vierkant om iets heen, bv. om een toetje),
paspoort (rood boekje met gouden embleem), besluit (zwarte map met goud zegel, vel met `text` en `size`, en een
krabbel als handtekening), slee (oranje reddingsslee van de pistedienst, 2 m lang langs y, trekstangen naar -y),
pistebord (paaltje met bord; `text`, `color`, `ink`, `size`, en een tweede bord met `text2`/`color2`).
boterham (staand sneetje brood met korst, voorkant naar -y, ~0,3 m bij scale 1; pos = onderkant), pot (pot
stoofpeertjes: rood met gouden deksel en etiket; `text`, `size`), stoofpeer (rood glanzend peertje met steeltje).
bowl met `soep: "#C8602A"` = een kom soep in plaats van oliebollen.
tree: `versiering: false` = kale boom zonder ballen en piek, `color` (bv. bruin = dood), `glans: true` = plastic,
`breed: 0.4` = smal (ingepakt), `net: true` = witte netbanden. Liggend op een autodak: `rot: [0, -90, 0]`.
In de auto filmen: van voren, `yaw` tussen 84 en 106 (anders zit er een stijl voor het gezicht).
ziekenhuisbed (hoofdeind aan +y; patiënt `sit: true` op `[x, y + 0.2, 0.24]`; `blanket`), infuus (paal met zakje),
monitor (hartbewaking voor aan de muur), snowboard (los, plat langs x), stuifsneeuw (`n`, `w`, `seed`).
`steak` met `eyes: true` kijkt terug.
`hand` met `grip: thumb` is een duim omhoog.

**Decors (`set: {type: ...}`):** studio (effen achtergrond), room (kamer met vloer, muur, raam, lampjes),
exterior_night (huis met sneeuw), street_night (straat met huizen, lantaarns, vuurwerk),
party (huisfeest/kroeg met lichtjes, ballonnen, discobal, spandoek), snackbar (snackbar 's nachts),
bridge (ophaalbrug over een gracht; `open: 0..60` = hoek van de brugdelen, weg loopt langs x),
road (weg langs x met gras, stoepen en huizen; `rotonde: true` = rotonde met R 4,5 rond het midden),
examencentrum (parkeerplaats voor een gebouw met bord "EXAMENCENTRUM"),
loods (feestloods op een industrieterrein 's nachts: golfplaat, lichtreclame `tekst: "OUD & NIEUW"`, `neon`,
verlichte deur `deur_licht`, lantaarns `lamps`, dranghekken `hekken: [[x, y], ...]`),
alpen (sneeuw, bergen, een chalet met verlichte ramen op `chalet: [x, y]`, dennen en maanlicht `maan: 0.8`;
`groen: true` = wintersport zonder sneeuw: gras, groene bergen met een miezerig wit topje, zon `zon: 2.2`;
`piste: true` = groene helling met één witte streep kunstsneeuw en een sleeplift, onderaan op
`piste_pos: [x, y]`, met `helling` (graden), `piste_breed` en `piste_uitloop`; `dag: true` = sneeuw maar
overdag, zonder maan: gebruik dan `light: sneeuw` (zachter dan `day`, anders wordt de sneeuw spierwit);
`helling_kleur` = kleur van de helling, `zon: 1.3` = sterkte van de zon),
eetzaal (eetzaal van een skihotel: blokhutwanden, ramen met sneeuw en geruite gordijnen op `windows: [x, ...]`,
gewei `gewei_x`, bord `tekst` (`tekst_w`, `tekst_z`), hanglampen `lamps: [[x, y], ...]`; achterwand op `back`).
tankstation (snelwegtankstation: luifel met lichtgevende onderkant op 4 pilaren, twee pompen op x ±2,2,
winkeltje met verlicht raam, wc-deur met bord "WC  1 €" op x 3,6, groen naambord `name` (standaard
"TANKSTATION"), dennen erachter; `back` (standaard 7), `kleur`, `wall`).
`road` met `sneeuw: true` = alles wit (Nederland onder de sneeuw); `exterior_night` met `sneeuw: false` =
het huis zonder sneeuw (nat gras, stoep), mooi met `light: morning`.
Licht: warm, night, studio, alarm, newyear, spot, party, club, morning, day (zonnig buiten), sneeuw (zonnig in
de sneeuw, zachter), film (donker
met blauw tv-licht), romantic (roze, mooi voor een herinnering).

## Bij het posten

Zie `GROEIPLAN.md`. Kort: de video heeft al zachte eigen muziek. Voeg je in TikTok toch een trending
geluid toe, zet dat dan op 5% en het originele geluid op 100%. Bijschrift uit `_post.txt`,
label "AI-gegenereerd" aanzetten.
