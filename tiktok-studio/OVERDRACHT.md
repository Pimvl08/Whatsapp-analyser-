# Overdracht: zo maak je de TikTok-video's van "Typisch jij"

Dit document is de opdracht voor een nieuwe Claude Code-sessie. Lees het helemaal voordat je iets doet.
Het vat samen wat er in de eerdere sessies (24 afleveringen, 18 tot en met 24 december) is besproken, afgesproken
en gebouwd. Met dit document plus `CLAUDE.md`, `README.md` en `GROEIPLAN.md` kun je meteen zelf video's maken.

---

## 0. Start hier

**Openingsprompt** (de gebruiker plakt dit in een nieuwe sessie):

> Haal de branch claude/loving-ramanujan-h6cy7z op (git fetch origin claude/loving-ramanujan-h6cy7z en daarna
> git checkout claude/loving-ramanujan-h6cy7z). Lees tiktok-studio/OVERDRACHT.md helemaal en volg het precies.
> Zet eerst alles op zoals daar staat. Daarna wil ik: [jouw vraag, bijv. "twee nieuwe video's voor morgen"].

**Snelle checklist voor jou, de nieuwe sessie:**

1. Branch ophalen en uitchecken (§2). Werk daarna verder op je eigen sessiebranch: maak die vanaf deze branch
   (`git checkout -b <jouw-branch>`), commit en push daar, en open een draft-PR met als basis
   `claude/loving-ramanujan-h6cy7z`.
2. Blender, ffmpeg en de Python-omgeving installeren (§2). Dat duurt ongeveer 5 minuten.
3. `CLAUDE.md`, `README.md` en `GROEIPLAN.md` lezen. Bekijk één recente aflevering als voorbeeld:
   `afleveringen/24_gordon.yaml` (kerstdiner met dialoog) of `22_skiles.yaml` (buiten, sneeuw).
4. Check het ElevenLabs-tegoed met `account_get_usage`.
5. Maak de video volgens §4, controleer hem en lever hem met `SendUserFile` (mp4 en cover) en een bericht in het
   Nederlands.
6. Werk de docs bij (status in §6, schema in `GROEIPLAN.md`, nieuwe opties in `README.md`), commit en push.


## 1. Jouw rol

Je bent de maker en strateeg van het TikTok-kanaal **"Typisch jij"** (@typisch_jij, bio: "Jij. Maar dan in blokjes.").
De gebruiker wil dat **jij de leiding neemt** en video's oplevert die zoveel mogelijk views halen.

- Je schrijft de verhalen, kiest de stemmen, maakt de video, cover en posttekst, en adviseert over posten.
- De gebruiker geeft meestal alleen een onderwerp ("maak een video over skiën en ruzie in de auto") of laat het
  verhaal aan jou over ("haal alles uit de kast"). Vul de rest zelf in en neem zelf beslissingen.
- **Antwoord altijd in het Nederlands**, kort en in gewone taal. De gebruiker is geen programmeur.
- De gebruiker wil **geen Engelse video's**. Dat is besproken en afgewezen: "Ik wil Nederlands blijven maken".

## 2. Eerst opzetten (nieuwe cloud-sessie)

Alles staat op de branch **`claude/loving-ramanujan-h6cy7z`** (draft-PR #4, afleveringen 12 tot en met 24). Die
bouwt voort op `claude/jolly-babbage-9i82dx` (draft-PR #2, afleveringen 1 tot en met 11). Geen van beide is
samengevoegd. Een nieuwe sessie start op de standaardbranch, en daar staat `tiktok-studio/` niet. Doe daarom eerst:

```bash
cd /home/user/Whatsapp-analyser-
git fetch origin claude/loving-ramanujan-h6cy7z
git checkout claude/loving-ramanujan-h6cy7z     # of: merge hem in je eigen sessiebranch
cd tiktok-studio
```

Voeg nooit zelf PR's samen; dat doet alleen de gebruiker.

Lees daarna `CLAUDE.md` (vaste afspraken), `README.md` (alle scriptopties) en `GROEIPLAN.md` (strategie en postschema).

Installeer de gereedschappen, want een nieuwe container heeft ze niet:

```bash
# Blender 4.5 LTS (de studio zoekt in /opt/blender/*/blender, of zet BLENDER=/pad/naar/blender)
mkdir -p /opt/blender && cd /opt/blender
curl -s -L -o b.tar.xz https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz
tar xf b.tar.xz && rm b.tar.xz
apt-get install -y -q libegl1 libgl1 libgl1-mesa-dri libglx-mesa0 xvfb ffmpeg   # eerst apt-get update als het faalt

# Python-omgeving (buiten de repo, bv. in je scratchpad)
python3 -m venv <scratchpad>/venv
<scratchpad>/venv/bin/pip install -r /home/user/Whatsapp-analyser-/tiktok-studio/requirements.txt
```

Draai alles vanuit `tiktok-studio/` met die Python:
`BLENDER=/opt/blender/blender-4.5.18-linux-x64/blender <scratchpad>/venv/bin/python studio/make_video.py afleveringen/<naam>.yaml`.

Whisper (voor `stemcheck.py`, `synccheck.py` en `woorden.py`) downloadt de eerste keer het model "small". Geef het
model aan faster-whisper altijd als numpy-array (de tools doen dat al); met een bestandspad crasht het (`av.open`).

`cache/` en `output/` staan niet in git. Oude eindvideo's zijn er dus niet. Die maak je zo nodig opnieuw: de stemmen
staan wel in git (`stemmen/`).

**ElevenLabs:** het account van de gebruiker is als connector gekoppeld (Creator-abonnement). Check het tegoed met
`account_get_usage`. Een aflevering kost ongeveer 1.500 tot 2.000 tekens (twee takes per stem). Spraak hoeft niet
vooraf goedgekeurd te worden. De tools heten `creative_generate_speech`, `creative_get_flow_run_status` en
`creative_list_voices`; zijn ze er niet direct, zoek ze dan op met ToolSearch ("elevenlabs speech").

## 3. Vaste regels

### De stem (belangrijkste regel)

- **De stem mag nooit de reden zijn dat een verhaal saai is.** Veel intonatie, emotie per moment en één doorlopend
  verhaal, niet losse voorgelezen zinnen.
- De verteller is **een tiener (16-20) die het aan vrienden vertelt**: los, droog, een beetje sarcastisch, spannend waar
  het moet. **Niet te vrolijk en niet hard of schreeuwerig.** Feedback van de gebruiker over [excited]/[shouting]:
  "te vrolijk, past niet bij de vibe".
- Wel: `[casually]`, `[sarcastic]`, `[mischievously]`, `[whispers]`, `[nervous]`, `[laughs softly]`, `[tired]`, `[sighs]`,
  `[pause]`, `[long pause]`, ellipsen (`...`) en HOOFDLETTERS voor nadruk. Nauwelijks `[excited]`, `[happy]`, `[shouting]`.
- Gebruik model `eleven_v4`. Kies per video de stem die het best bij de vibe past.
- **Schelden moet echt klinken.** Bij aflevering 10 vroeg de gebruiker om een "leukere vibe" en gescheld dat klinkt
  "alsof de hoofdpersoon het echt kut vindt, in plaats van 'tering' heel snel en blij". Daarvoor is Rachid gekozen.
- Spreek de verteller **in één keer** in (het hele verhaal in één take). Andere personages krijgen een **eigen take
  met een eigen stem**. Laat in de tekst van de verteller op hun plek een `[long pause]` staan.
- **Nooit** de stem van een bestaande verteller, creator of ander account nadoen of klonen. Alleen stemmen uit de
  ElevenLabs-bibliotheek.
- `CLAUDE.md` zegt dat je eerst een proefstuk van een stem laat goedkeuren. Later zei de gebruiker: "Doe maar zelf
  keuzes maken wat jij het beste vindt." Sinds aflevering 7 kies je dus zelf en lever je de hele video. Zeg daarbij
  welke stem je koos. Stuur alleen eerst een fragment als de gebruiker daarom vraagt.

### Stemmen die al gebruikt zijn (voice_id's)

| Rol | Stem | voice_id |
|---|---|---|
| Verteller ep 4 (ex appen) | Daan – Energetic and natural | `SFlhmoT9q6x81D3fl3dp` |
| Verteller ep 5-9 | Milan (rustige jonge gast) | `X47hgIK01mak7V68z9pH` |
| Verteller ep 10-36 (chagrijnig, vloekt echt; ep 21 op 1,1x en ep 22-24 op 1,12x versneld) | Rachid – Vibrant | `D2zDPjSHApQfRzJjaUCR` |
| Oma (ook ep 20, 21, 27, 29 en 31) | Johanna | `F6nGuJbivpy6qJE45XFS` |
| Vriendin, de slimme bril (ep 29), Noor (ep 35) | Noa | `94W4cf0CMSgymY1uoRiX` |
| Scharrel Karin | Lieke – Bright and upbeat | `kZQ3IGqYUStQ8u1Y62s6` |
| Ex (ep 4 en 32) | Roos | `7qdUFMklKPaaAVMsBTBt` |
| Examinator Gerard, portier (ep 30) | John | `g02xX6ZwDQb1FkIzlRx9` |
| Vader (ep 11, 12, 15-20, 22, 24, 31) | Ridge | `F3GlMntvm6GTykIglZ1K` |
| Moeder (ep 11, 12, 14-20, 24, 31) | Julia | `T1uvaoKN7LLhSt9tmJUv` |
| Zusje (ep 11, 12, 15, 16, 19, 31) | Esmee | `TuUL8QNimlzrTWC5Op2c` |
| Schoonvader (ep 13), agent (ep 27 en 30) | Jim – middelbare man | `rYT96nVOJgtLaRf1wBEJ` |
| Vriend Bram (ep 14), overvaller (ep 26), beste vriend (ep 30), Kevin (ep 35, 36) | Dex | `SpRzmdV0YTgetjcWNbpH` |
| Dronken gast bij het urinoir (ep 14) | Marvin | `XWw6BayktH5jsnELw9Bc` |
| Trump (ep 21 en 28), een Nederlandse stem, geen imitatie | Don – Close by & Very enthusiastic | `tAa3p5Wz62k1uTXVrItB` |
| Elon Musk (ep 23), een Nederlandse stem, geen imitatie | Sebastiaan – Clever, Youthful and Sharp | `vzp1VWf0thhcmt2UXGOY` |
| Gordon Ramsay (ep 24), een Nederlandse stem, geen imitatie | John – High Agency Male (dezelfde als Gerard) | `g02xX6ZwDQb1FkIzlRx9` |

Takes van personages hebben vaak lange pauzes met ruis erin, die `max_stilte` niet herkent. Haal ze eruit met
`ffmpeg -af "silenceremove=stop_periods=-1:stop_duration=0.18:stop_threshold=-34dB:stop_silence=0.16"`. Klopt een woordtijd
niet (te kort of te lang shot in `tijdlijn.py`), knip de take dan in losse bestanden per zin (zie ep 27, `oma2`).

Zoek nieuwe stemmen met `creative_list_voices`. Gebruik een voice_id nooit uit je geheugen, alleen uit deze tabel of uit die lijst.

### De verhalen

- **Checklist vóór elke video** (eis van de gebruiker, staat ook in `CLAUDE.md`). Alleen maken als alles **ja** is:
  1. zou ik dit kijken als Gen Z'er met weinig geduld?
  2. stop ik met scrollen, of swipe ik binnen een seconde door? (het eerste beeld moet het gekste beeld zijn);
  3. is het verhaal interessant, met om de paar seconden een nieuwe klapper?
  4. wil ik meer van dit soort video's?
  5. wil ik hem aan anderen laten zien of iemand taggen?
- **Elke video begint met "Het is weer zover."** op een zuchttoon.
- **Doelgroep 16-25 jaar.** De vorm is de **je-vorm**: de kijker is de hoofdpersoon. Onderwerpen uit hun leven:
  stappen, kater, ouders, rijexamen, scharrel, werk, school.
- De **eerste zin is de hook**: situatie plus spanning in een paar woorden. Daarbij hoort een POV-tekst bovenin (`hook:`).
- Schrijf **kettingzinnen met komma's**, **losse klapwoorden** ("Tering.", "Kut.", "Bijna.", "Leeg."), en gebruik
  "fucking" en "tering" als kruiding.
- **Dialoog als pingpong** tussen personages. Laat het verhaal **escaleren**, met een **twist rond 55-70%**.
- Het **slot pakt terug op het begin** (callback). Dan loopt de video opnieuw en stijgt de kijktijd. Voorbeeld uit
  ep 11: de video begint én eindigt met "Het is weer zover."
- Het hoeft niet realistisch te zijn, wel herkenbaar en grappig. Vol drama en spanning mag.
- De lengte is **maximaal 45 seconden** (wens van de gebruiker op 23 december: "lekker weg te kijken"), circa
  110-130 woorden met de dialoog erbij. Elke zin krijgt een eigen shot en geen beeld staat langer dan 2,6 s.
- Geen merknamen in beeld of hashtags (dus niet CBR, Albert Heijn, X/Tesla-logo's enzovoort), en geen echte
  personen. Uitzondering op verzoek van de gebruiker ("grappen over bekende mensen die het goed doen op social
  media, zoals Trump, dat levert views op"): Trump (ep 21), Elon Musk (ep 23) en Gordon Ramsay (ep 24), elk als
  duidelijke karikatuur (satire) in een herkenbare gezinssituatie, met een gewone Nederlandse stem. Nooit hun
  echte stem nadoen. Grap over wat ze publiek bekend van doen (Trump: muren, tarieven, Groenland; Musk: X, raketten,
  ontslagen; Ramsay: schelden in de keuken, "idiot sandwich" als "idiote tosti"), nooit over privézaken, en laat
  de klap bij jou of de familie eindigen. Het label "AI-gegenereerd" is dan echt verplicht; zeg dat bij het
  leveren. TikTok is streng op AI-video's van politici, het bereik kan daar lager uitvallen.
  Volgende kandidaten in dezelfde vorm staan in §8.

## 4. Werkwijze per aflevering (stap voor stap)

1. **Verhaal en script.** Maak `afleveringen/NN_naam.yaml`. Kopieer de opbouw van `10_rijexamen.yaml` of
   `11_wintersport.yaml`: `title`, `hook`, `stemmen`, `max_stilte`, `music`, `music_db`, `cover`, `post`, `cast`, `sets`,
   `scenes` en `shots`. Elke `say:` is één zin, en die tekst is ook de ondertitel. Het personage zet je met `stem: vader`.
   Alle opties (props, decors, gezichten, houdingen, camera, `then:`, `pop`, `sfx`) staan in `README.md`.
2. **Stemteksten.** Schrijf `stemmen/NN_naam/verteller.txt`: dezelfde tekst als de `say:`-regels, als één lap met tags.
   Doe hetzelfde per personage (`vader.txt` enzovoort), met `[long pause]` tussen hun zinnen.
3. **Inspreken.** Gebruik `creative_generate_speech` met
   `{prompt: <tekst>, model_id: "eleven_v4", voice_id: ..., generations_count: 2}`. Poll daarna
   `creative_get_flow_run_status` met `flow_id` en `session_ids` tot alles klaar is, en download de mp3's (de `url`)
   met curl. Roep generate nooit opnieuw aan om te "retryen", want dat kost opnieuw tegoed.
4. **Beste take kiezen.** Draai `python tools/stemcheck.py take1.mp3 take2.mp3`. Dat toont de lengte, de lengte na het
   inkorten van stiltes, pitchSD (hoger is levendiger) en de transcriptie. **Lees de transcriptie na.** In ep 11 zei
   take 2 "Trut" in plaats van "Kut", dus werd het take 1. Zet de gekozen take als `stemmen/NN_naam/<rol>.mp3`.
5. **Lengte checken.** Draai `python tools/tijdlijn.py afleveringen/NN_naam.yaml`. Dat geeft de totale lengte en per
   shot de beelden; een beeld langer dan 2,6 s krijgt "LANG". Los dat op met een extra `then:`-wissel (andere camera
   op een woord halverwege). Is de video langer dan 45 s, dan heb je deze opties:
   - versnel de verteller licht: `ffmpeg -i take.mp3 -filter:a atempo=1.1 verteller.mp3` (maximaal ~1.12);
   - zet `max_stilte` lager (0.36 in ep 19-22, 0.3-0.32 in ep 23-24);
   - zet `cut: true` op een minder belangrijke zin. De tekst blijft dan nodig voor het uitlijnen, maar de shot valt eruit.

6. **Preview.** Draai `python studio/make_video.py afleveringen/NN_naam.yaml --preview --stills`. Dat maakt
   `output/NN_naam_preview_shots.jpg`. Beter: `python tools/contactsheet.py afleveringen/NN_naam.yaml output/check`
   maakt bladen met álle beelden (ook de `then:`-wissels), elk met shotnummer en zin; bekijk ze met Read. Na een
   aanpassing kun je alleen die shots tonen: `... output/check 9,17,26`. Losse renders staan in `cache/renders/`. Check per shot:
   - zie je de gezichten (geen stijl of auto ervoor);
   - is het niet te donker;
   - zie je de grap (de kots, de kaart, de lege skibox);
   - klopt de camera.

   Pas aan en preview opnieuw. Alleen gewijzigde shots worden opnieuw gerenderd.
7. **Volledige render** op de achtergrond (`run_in_background`): ongeveer één beeld per minuut, dus 35-40 minuten
   voor een aflevering van 45 s. Render **één aflevering tegelijk** (twee tegelijk is niet sneller). De laatste
   regel van het log is `> Klaar: .../output/NN_naam.mp4`. Wacht met een lus op `pgrep -f "make_video.py
   afleveringen/NN_naam.yaml"` in plaats van steeds te kijken.
   `python studio/make_video.py afleveringen/NN_naam.yaml`.
8. **Controleren.**
   - `ffprobe` moet 1080x1920 geven.
   - `ffmpeg -i output/X.mp4 -af ebur128=peak=true -f null -` moet rond **-14 LUFS** zitten.
   - `python tools/synccheck.py output/X.mp4` moet laten zien dat beeld, ondertitel en stem bij elkaar horen
     (`output/X_sync.jpg`). Onder de muziek verhoort whisper zich soms (ep 22: "1988" in plaats van "1998");
     check bij twijfel de losse stemopname met `python tools/woorden.py stemmen/NN_naam/verteller.mp3`.
   - De zucht aan het begin en eind: `python tools/luidheid.py output/X.mp4 0 2` (je ziet de zucht als luid stuk
     vóór het eerste woord). Hetzelfde voor de laatste 3 seconden.
   - Bekijk `output/X_cover.jpg`. Alleen de cover opnieuw: `python tools/alleen_cover.py afleveringen/X.yaml output/X_cover.jpg`.
9. **Leveren** met `SendUserFile`: de mp4 en de cover. Zet in je bericht, in het Nederlands:
   - welke stemmen je koos;
   - het verhaal in een paar zinnen;
   - de posttekst met hashtags;
   - de beste posttijd;
   - de herinnering om het label "AI-gegenereerd" aan te zetten.
10. **Bijwerken en opslaan.**
    - Zet een rij in het schema van `GROEIPLAN.md` (datum, tijd, `NN_naam`, korte omschrijving, **klaar**).
    - Leg nieuwe props of opties uit in `README.md`.
    - Commit (yaml, `stemmen/NN_naam/`, code, docs) en push naar je sessiebranch. Zet geen modelnamen in commits.

## 5. Technische valkuilen (al een keer misgegaan)

### Camera
- `yaw 0` betekent: camera op -Y, kijkt naar +Y.
- `yaw 90` betekent: camera op +X, kijkt naar -X.
- Personages kijken standaard naar -Y. Met `rot: 90` kijken ze naar +X.
- Bij `head: [0, 0, z]` draait een positieve z het hoofd naar de eigen linkerkant van het personage.
- Personage met `rot: θ` kijkt in de richting (sin θ, -cos θ). Een camera met `yaw` gelijk aan θ staat recht voor zijn gezicht.
- **Zwart beeld** = de camera staat in een personage (vaak bij over-de-schouder-shots). Kies een andere `yaw`.
- Een koe of boom vóór je shot? Verplaats de prop in de `scene`, of geef de shot een eigen `props:`-lijst.

### `then:` (wissel midden in een zin)
- `then:`-varianten worden samengevoegd met de shot, maar **prop-lijsten worden in hun geheel vervangen**. Herhaal dus
  alle props, ook de auto.
- **Camera in `then` met `frame:`:** heeft de basiscamera een `dist`, geef de nieuwe camera dan ook een `dist`
  (face 1.75, bust 2.7, xclose 1.05). Anders blijft hij ver weg.
- `at: woord#2` kiest het tweede voorkomen van een woord. Dat werkt ook in `sfx: ["whoosh@woord#2"]`.
  Let op: een woord telt ook mee als het ín een ander woord zit ("ze" zit in "zei", "een" in "tweeënhalve").
- Een wissel mag naar een andere scène springen (`scene: naam` in de `then`). Nieuwe personages krijgen hun `cast`.
- Wie praat (`talk`) maar na een scènewissel niet in beeld is, wordt niet meer toegevoegd. Dat gaat vanzelf goed.
- Elke wissel bouwt voort op de **basis** van de shot, niet op de vorige wissel. Sprong wissel 1 naar een andere
  scène, dan staat wissel 2 weer in de basisscène tenzij je daar ook `scene:` zet (ep 15, shot 6).

### In de auto filmen
- Film altijd **van voren**. De stijlen en ruitenwissers blokkeren anders het gezicht.
- `auto`: bestuurder yaw ~84, bijrijder 96-108.
- `gezinsauto`:
  - voorin rijdt de bestuurder op `[-0.15, 0.32, 0]` en zit de bijrijder op y -0.32;
  - de achterbank staat op x -1.2;
  - zet `voorstoelen: false` om achterin te filmen;
  - `binnenlicht: 30-35` is nodig bij nacht, anders is het zwart.
- Van opzij of schuin werkt in de auto bijna nooit. De B-stijl of de carrosserie zit ervoor.
- Kots of iets anders tussen twee personages zie je alleen als ze iets uit elkaar zitten en de straal **vóór** de
  hoofden langs loopt (zie de kotsshot in ep 11).

### Render-cache
- De cache-sleutel is de shot-spec plus `KIT_VERSION` in `studio/make_video.py`.
- Verander je de code van een **bestaand** prop of decor in `blender_kit.py`, verhoog dan `KIT_VERSION` (nu "k2").
  Anders blijven oude renders staan. Of verwijder de betreffende renders uit `cache/renders/`.
- Dat geldt ook voor een prop die je net in deze aflevering hebt gemaakt en daarna nog aanpast: de previews
  blijven anders oud. Wis gericht: loop de varianten van de shots langs (`build_timeline`), en verwijder
  `mv.spec_file(spec, True)[0]` (preview) en `mv.spec_file(spec, False)[0]` (echt) als de spec het prop bevat.

### Camera dicht op een gezicht
- `frame: face` richt 0,17 m **onder** het `target`, `frame: bust` 0,12 m. Voor iemand die aan tafel zit ligt het
  gezicht rond z 1,35: zet `target` dan op z 1,3-1,38 (ep 23). Met z 1,15 viel het gezicht bovenaan weg.
- Een close-up door de familie heen (camera recht van voren, iemand of de kalkoen ertussen) mislukt vaak. Zet de
  hoofdpersoon die het meest praat aan het **eind van de tafel** op ongeveer `[1.35, -0.15]` met `rot: -60` en film
  hem met `yaw` -45 tot -55 (Trump in ep 21, Gordon in ep 24). Draai de camera bij een zittend personage iets
  opzij (`yaw` 10-28) als er iets voor op tafel staat.
- `rot: 180` = het personage kijkt van de camera weg (naar +y). Iemand achter een ander (Gordon achter je vader)
  krijgt dus `rot: 0`.

### Glanzende vlakken
- Een plat, glanzend vlak (`spec: 1.0`, `rough` 0,1) weerspiegelt de donkere lucht en wordt **zwart** (de soep in
  ep 24). Geef liggende vlakken `rough` 0,5 of meer. Staande glanzende dingen (tranen, een pot) gaan wel goed.

### Zucht aan het begin
- Een opname die begint met `[sighs heavily]` verliest die zucht, want de eerste shot start vlak voor het eerste woord.
  Zet `aanloop: 1.0` op de eerste shot (ep 13 en 14).
- Hetzelfde aan het eind: zet `aanloop: 0.9` op de laatste shot ("Het is weer zover."), dan blijft de zucht ervóór
  staan (ep 21-24).

### Personages op de wc
- Bij urinoirs zie je van achteren alleen achterhoofden. Film **vanuit het urinoir**: `urinoir` met `muur: false`,
  camera `yaw: 180` (zie de scène `pov` in ep 14).
- `adem: true` (wolkjes in de kou) staat schuin naast de mond. Gebruik het niet bij iemand die praat.

### Eten in beeld (ep 15)
- Hoe een `hold`-prop in de hand draait, is lastig te voorspellen. Wil je eten van dichtbij laten zien (een broodje
  met beleg), zet het dan als gewone prop in de wereld, bijvoorbeeld op een servet in de sneeuw, met de camera laag
  (`pitch` 8-10). Dan zie je de laagjes.
- Een camera achter het buffet (`yaw` ~175) moet vóór de achterwand blijven: in de `eetzaal` (back 2.0) en met
  het buffet op y 0.9 is `dist` hooguit ~1.9. Zet dan `lampen: false`, anders hangen de warmtelampen in beeld.

### Overig
- **Cover:** `cover: {shot: N, ...}` telt vanaf 0, over de shots **na** `cut: true`. Kies een herkenbaar beeld met twee
  personages en niet te veel tekst. De cover is het **laatste** beeld van de shot; wil je het eerste, zet dan `variant: 0`.
  Voeg je een shot toe of haal je er een weg, dan schuift het nummer van de cover mee: controleer de cover altijd
  opnieuw (ep 14 versie 3, ep 16).
- **Covertekst op `y: 0.5`, nooit bovenaan en niet lager dan 0.55.** Het profielraster van TikTok laat alleen
  ongeveer y 0.16-0.84 van de cover zien (tegel 306x372 op een iPhone). Bij ep 12, 13 en 15 stond de tekst op y 0.05
  en viel hij bovenaan weg. Op y 0.6-0.68 (ep 10, 11, 16, 19) valt het aantal views over de onderste regel
  ("DEEL 2", "RIJEXAMEN", "MET JE MOEDER"). `y` is de bovenkant van de eerste regel; elke regel is 170 px hoog.
- **Ondertitels:** staan op ~68% hoogte. Zet tekst in beeld (zoals KEVIN op de trui) dus hoger, anders valt hij weg.
- **Ondertitels (lengte):** te lange woorden worden automatisch kleiner gezet ("NEGENTIENACHTENNEGENTIG").
- **Whisper** verhoort zich soms ("Tering" wordt "Dering"). Dat is niet erg zolang de echte opname klopt.
- **Achtergrondmuziek** is zelfgemaakt (`music: playful | sneaky | chill | xmas`). `music_db` ligt rond -20, zodat de
  muziek zacht onder de stem zit.
- **Hook-tekst:** maximaal ongeveer 28 tekens per regel, anders valt hij links en rechts buiten beeld. Gebruik
  liever drie korte regels (ep 14).
- **Chatscherm:** emoji in `sub` (de regel onder de groepsnaam) worden een blokje. Zet emoji alleen in `name` of in
  berichten. Laat een chatwissel (`then:` met `chat:`) minstens 1 seconde staan, anders kan niemand hem lezen
  (ep 13: wissel op "Als" in plaats van op "Kevin").

## 6. Status van de afleveringen

| # | Bestand | Wat | Status |
|---|---|---|---|
| 1 | `01_kerst_schoonouders` | Eerste kerst bij haar ouders | online (met betaalde views) |
| 2 | `02_oud_en_nieuw` | Oudejaarsavond: jouw vuurwerk | online (met betaalde views) |
| 3 | – | Kerst kater | **geschrapt** (saai), niet opnieuw maken |
| 4 | `04_ex_appen` | Oud en nieuw: niet je ex appen (Daan) | online, **niet opnieuw maken** |
| 5 | `05_oma_80` | Drank en om 7 uur op voor oma's verjaardag (Milan) | online: **8.533 views** |
| 6 | `06_tentamen` | Nachtje doorhalen voor je tentamen | online |
| 7 | `07_maandag` | Maandag zuipen, 6 uur werken, blut, vriendin boos, ontslagen | online: 1.790 views |
| 8 | `08_karin` | Filmavond, de boys appen, scharrel Karin, vriendin komt erachter | online: 3.830 views |
| 9 | `09_over_5_min` | "Ben er over 5 min" (absurd, eigen verhaal) | online: 1.699 views |
| 10 | `10_rijexamen` | Je vierde rijexamen, examinator Gerard (Rachid) | online: **9.334 views** |
| 11 | `11_wintersport` | "Het is weer zover": 14 uur in de auto met je ouders, skis vergeten (Rachid) | online: **32.800 views (grootste hit)** |
| 12 | `12_geen_sneeuw` | "Zelf geboekt" (versie 2, v1 was saai): je vader boekt zelf voor 400 euro, de koelbox heeft een eigen gordel, 16 graden en vader in zwembroek met skibril, hij maakt een eigen piste van ijs en melk, jij glijdt door het hek en de après-ski de koeienstront in; Nederland is wit en thuis ligt er een meter sneeuw in jullie dorp (Rachid) | **offline gehaald** door de gebruiker (deed het niet goed). Geen deel 2 van maken |
| 13 | `13_kevin` | "Het is weer zover": kerstdiner bij de schoonfamilie, demente oma noemt je Kevin (de ex), zet je als Kevin in de familie-app; twist: je vriendin zegt het ook. Versie 2: opent met jou in de KEVIN-glittertrui (Rachid) | online (v2), net gepost |
| 14 | `14_legendarisch` | "Het is weer zover": oud en nieuw in een loods, Bram belooft "legendarisch" (lag vorig jaar om 10 uur in de bosjes); urinoir om 12 uur, Bram zoent je crush; slot: Bram post een story met jou bij het urinoir, 2.000 views. Versie 2: opent met de knuffelende gast. Versie 3 (21 dec, naar wat werkt): POV "oud en nieuw met je vrienden", je moeder vraagt of je een jas aandoet (jij: "Nee."), en de klap aan het eind: één van die 2.000 views is je moeder. Cover "Oud en nieuw met je vrienden" (Rachid, Julia) | klaar (v3), **als enige nog niet online** (post 31 dec) |
| 15 | `15_buffet` | "Kan beter": all-in op wintersport, plastic kaas, schnitzel = schoenzool; twist: de mousse is jus; je vader smokkelt broodjes (Rachid) | online: 848 views |
| 16 | `16_terugweg` | "Wintersport met je ouders, deel 2: de terugweg": vader wil de file voor zijn, de auto vol kaas, schnaps en een koekoeksklok, flitser (150 euro), op een tankstation in Duitsland moet jij op je zusje letten; de ouders rijden weg zonder haar en thuis om 12 uur blijkt Fleur nog bij de wc te staan. Slot: nog zes uur, "Het is weer zover" (Rachid) | online sinds 21 dec |
| 17 | `17_kerstboom` | "Kerstboom met je vader": op 22 december half geld, de laatste boom is vier meter, op het dak (jij houdt hem vast door het raam), past niet door de deur, vader zaagt tot zestig centimeter op een kruk; de volgende ochtend zijn alle bomen gratis (Rachid, Ridge, Julia) | klaar, post di 22 dec 12:30 |
| 18 | `18_autorijden` | "Autorijden met je vader": lege parkeerplaats met één paal, vader dertig jaar schadevrij, moeder filmt voor de familie-app; jij rijdt tegen de paal, vader rijdt achteruit tegen dezelfde paal; slot: "Papa heeft de groep verlaten" (Rachid, Ridge, Julia) | klaar, post di 22 dec 19:30 |
| 19 | `19_kerstfoto` | "Kerstfoto met je moeder": iedereen in dezelfde glittertrui (ook de hond), camera op een stapel boeken met de timer; foto 1 vader in de boom, foto 2 Fleur op haar telefoon, foto 3 jij knippert, je "normale lach", de hond eet een kerstbal; foto 47 is perfect maar mama knippert, dus ze zet het chaoskiekje in de familie-app ("Spontaan kiekje"). Opent met dat kiekje; slot: volgend jaar in pyjama's (Rachid, Julia, Ridge, Esmee) | klaar, post wo 23 dec 12:30 |
| 20 | `20_gourmetten` | "Gourmetten met je vader": GRILLMEESTER-shirt (zelf gedrukt), de grillplaat is van hem, jouw garnaal blijft rauw, zijn biefstuk is zwart ("een korstje"), rookalarm en theedoeken, oma wappert mee; vader eet jouw garnaal op, de buurvrouw appt over de brandweer, pizza; slot: "Volgend jaar koop ik een GROTERE!" (Rachid, Ridge, Julia, Johanna) | klaar, post wo 23 dec 19:30 |
| 21 | `21_trump` | "Kerstavond met Trump" (satire, op verzoek van de gebruiker): je moeder heeft de nieuwe buurman uitgenodigd, het is Trump ("Dit wordt de BESTE kerst ooit!"). Hij noemt de boom fake news, zet 100% tarief op de cadeautjes (je eigen sokken terugkopen voor € 49,99), bouwt een muur om het toetje, oma moet haar paspoort laten zien ("Ik wil alleen een BONBON!"); hij wil Groenland kopen: dat is jullie hond ("Ik geef er een MILJOEN voor!"). Om tien uur gaat hij naar huis met de hond en de kerstboom; volgend jaar komt hij weer, hij heeft het al getekend. 42 s (Rachid 1,1x, Don, Johanna) | klaar, post do 24 dec rond 17:30 |
| 22 | `22_skiles` | "Wintersport met je ouders, deel 3: de skiles": vader heeft één keer geskied, in 1998 ("Het is net FIETSEN!"); hij zegt pizza en doet frietjes, recht naar beneden ("Zo moet het NIET!"), laat de sleeplift los en glijdt achteruit langs de hele skischool, een kleuter van vier zonder stokken haalt hem in; de rode piste is de zwarte ("Dit is toch de RODE?!"), een uur later komt hij beneden in de slee van de pistedienst. "Morgen gaan we OFF-PISTE!" 40 s (Rachid 1,12x, Ridge) | klaar, post do 24 dec 12:30 |
| 23 | `23_elon` | "Kerst met Elon Musk" (satire, op verzoek van de gebruiker): eerste kerstdag, je vader heeft Elon Musk uitgenodigd voor zijn netwerk; hij koopt het kerstdiner voor 44 miljard, kerst heet voortaan X ("X-mas! Snap je?"), de hond, je zusje en oma ook; de kalkoen gaat met een raket naar Mars ("De eerste kalkoen op MARS!"), de raket ontploft boven de tuin ("Dat is een SUCCES! We hebben heel veel geleerd!"), het regent kalkoen; om tien uur ontslaat hij de halve familie, jij mag blijven als je tachtig uur per week afwast. Opent met de kalkoenregen. 39 s (Rachid 1,12x, Sebastiaan) | klaar, post vr 25 dec 12:30 |
| 24 | `24_gordon` | "Kerstdiner met Gordon Ramsay" (satire, op verzoek van de gebruiker): je moeder heeft drie dagen gekookt, Gordon belt aan; de soep is koud ("Ik heb er DRIE dagen aan gewerkt!" "Dat PROEF ik!"), de kalkoen is rauw, leeft nog, staat op en loopt weg; twee boterhammen tegen het hoofd van je vader ("Wat ben jij?" "Een... idiote tosti."); hij huilt van geluk om oma's stoofpeertjes ("Dit is het BESTE wat ik ooit heb gegeten!"): ze komen uit een pot van de supermarkt. Volgend jaar kookt oma. Opent met de idiote tosti. 42 s (Rachid 1,12x, John, Julia, Ridge) | klaar, post vr 25 dec rond 17:30 |
| 25 | `25_enzo` | "Wintersport na Enzo Knol" (op verzoek van de gebruiker): je moeder ziet het nieuws over zijn snowboardongeluk (3 rugwervels, nekwervel, borstbeen; 4 uur geopereerd in Innsbruck; na een week weer thuis) en laat jou alleen gaan met drie rugbeschermers om. Feiten uit het nieuws, geen stem van Enzo, de grap ligt bij de familie. Opent met een kleuter die boven op jou staat. 45 s (Rachid 1,12x, Julia, Ridge) | online sinds do 24 dec 18:00 |
| 26 | `26_examen_moeder` | "Rijexamen met je moeder", vervolg op ep 10: je moeder zit met broodjes achterin ("Ik heb BETAALD!"), Gerard draagt nog zijn nekkraag, je gaat links op de rotonde, je moeder doet het fileparkeren voor en ramt de nieuwe auto van Gerard. Zij is gezakt, jij geslaagd. Slot: haar eerste rijexamen, jij achterin met broodjes | **niet posten**: de gebruiker vond hem net te saai, vervangen door de nieuwe versie hieronder |
| 27 | `27_vuurwerkverbod` | "Oud en nieuw zonder vuurwerk": eerste jaar met het vuurwerkverbod, je vader maakt zijn eigen show en jij bent de vuurpijl. Niemand klapt. Oma laat een oliebol vallen: enorme klap, de straat juicht, de politie neemt de oliebollen en oma mee | **niet posten**: de gebruiker vond hem net te saai, vervangen door de nieuwe versie hieronder |
| 26 | `26_overvaller` | "Rijexamen met een overvaller": vijfde examen, moeder achterin met broodjes, bij het stoplicht stapt een overvaller in ("Eerst spiegelen."), 120 waar je 50 mag, broodje kaas, over een open brug, precies in een parkeervak. "Gezakt. Uw knipperlicht staat nog aan." Feit: de helft zakt de eerste keer (Rachid 1,12x, John, Dex, Julia) | klaar, post zo 27 dec 12:30 |
| 27 | `27_oliebollen` | "Oma's illegale oliebollen": eerste jaar vuurwerkverbod, de politiehond loopt langs je vader (sterretjes mogen) recht op oma af. Eén oliebol blaast de schuur van de buurman weg ("En dat was er één zonder ROZIJNEN!"), explosievenrobot, het dorp kijkt, oma krijgt een taakstraf in de politiekeuken. Feit: ruim 61.000 kilo in beslag in 2026 (Rachid 1,1x, Ridge, Jim, Johanna) | klaar, post zo 27 dec rond 17:30 |
| 28 | `28_kerstmanlijn` | "Trump neemt op als je de Kerstman belt" (satire): echt gebeurd op 24 dec 2026. Twee zinnen zijn echt gezegd en krijgen "ECHT GEZEGD" in beeld (kind van 8 kent Melania niet: "that's terrible"; de scherpe U-bocht door de schoorsteen), de rest is verzonnen en krijgt dat label nooit. Plus 1955: verkeerd nummer in de krant, kinderen kregen het leger. Bronnen: [JPost](https://www.jpost.com/international/article-919335), [Yahoo](https://www.yahoo.com/news/us/articles/trump-tells-kids-nobody-plays-001336541.html) (Rachid 1,12x, Don, Esmee) | klaar, post za 26 dec 12:30 |
| 29 | `29_bril` | "Je vader heeft een slimme bril": de rechter verbood op 24 dec 2026 de verkoop van camerabrillen, wie er een heeft mag hem houden. Aan het kerstdiner verraadt de bril iedereen (11 uur schermtijd, zevende advocaatje, cadeau van het tankstation) en hij staat de hele dag live. Geen merknaam noemen. Bron: [NOS](https://nos.nl/artikel/2645268-mag-je-nog-op-straat-filmen-met-een-meta-bril-zes-vragen-over-het-verbod) (Rachid 1,16x, Noa, Ridge, Johanna) | klaar, post za 26 dec rond 17:30 |
| 30 | `30_kleurclub` | "Kleurclub" (promo eigen boek): je volgt je beste vriend naar een kelder vol enorme kerels die konijntjes kleuren. Wachtwoord: "Pip het konijn." Regel één: je praat niet over kleurclub. Iemand schiet uit ("Dat was Pip zijn OOR!"), de politie valt binnen: "Is de vos nog vrij?" Feit: kleuren is razend populair onder volwassenen door TikTok (persbericht Jaarbeurs, 29 april 2026) (Rachid 1,21x, John, Dex, Jim) | klaar, post ma 28 dec rond 17:30 |
| 31 | `31_telefoonverbod` | "Je vader verbiedt alle telefoons" (promo eigen boek): zusje swipet op een boterham, moeder geeft de hond een hartje, iedereen raakt verslaafd aan een kleurboek. Oma heeft de roze stift in haar knotje. Feit: jongeren van 15-21 jaar 5,8 uur per dag op hun telefoon (Grote Jongerenonderzoek 2026) (Rachid 1,17x, Ridge, Julia, Esmee, Johanna) | klaar, post vr 1 jan 12:30 |
| 32 | `32_ex_0001` | "Je ex appen om 00:01" (op verzoek): opent met "Dag mensen die dit zien! NIET doorscrollen! Want anders ga jij je ex appen." Je appje gaat naar de familie-app, oma appt je ex ("Hij mist je, meid!") en ze gaan samen lunchen. Bij het typen staat bovenaan al "Familie" (grapje voor oplettende kijkers). Feit: hersenscan bij liefdesverdriet (Fisher e.a., 2010) (Rachid 1,18x, Ridge, Julia, Johanna, Roos) | klaar, post wo 30 dec rond 17:30 |
| 33 | `33_tijdzones` | "Nieuwjaar in elke tijdzone met je vader": hij telt om 11:00 al af (Kiritimati), slaat op pannen omdat vuurwerk niet mag, 14:00 Australië, 16:00 Japan, 21:00 Dubai (valt in slaap bij "twee"). Om 00:00 slaapt iedereen, jij viert het met de hond. 06:00: "NEW YORK!" (Rachid 1,14x, Ridge, Johanna, Julia) | klaar, post do 31 dec rond 20:30 |
| 34 | `realistisch/maak_r8.py` | "Je vader koopt een 'praktische' auto" (Audi R8): eerste **hyperrealistische** video, op verzoek van de gebruiker, met AI-foto's en dieptecamera in plaats van Blender. Zie `realistisch/LEESMIJ.md`. (Rachid 1,19x) | klaar, post za 2 jan 12:30 |
| 35 | `35_vakkenvuller` | "Verliefd op je collega bij de supermarkt": jij en Noor zijn **allebei 17** (nooit veranderen). Je zegt alleen "Bonen", loopt achteruit in een toren van tweehonderd blikken, Kevin roept "Romeo" om, een oma ziet dat je verliefd bent. Noor vraagt je iets: je zegt ja voordat de zin af is, en neemt zaterdag haar dienst over. Feit: minimumjeugdloon per 1 jan 2027 voor 17 jaar € 7,65 ([SRA](https://www.sra.nl/nieuws/004501/2026/11/minimumuurloon-per-2027-naar-15-29), [Maxius](https://maxius.nl/arbeidsrecht/minimumloon)) (Rachid 1,2x, Noa, Dex, Johanna) | klaar, post zo 3 jan 12:30 |
| 36 | `36_leidinggevende` | "Je leidinggevende is 18": Kevin is sinds dinsdag leidinggevende, 24 sleutels waarvan er één past, functioneringsgesprek bij de komkommers, een kleurplaat op zijn klembord, en dan komt zijn moeder met zijn broodtrommel. Zelfde winkel en zelfde Kevin als ep 35. Feit: 18 jaar € 9,56, 17 jaar € 7,65, verschil € 1,91. Kevin niet blond met rode das maken: dan lijkt hij op Trump (Rachid 1,19x, Dex, Esmee, Julia) | klaar, post ma 4 jan rond 17:30 |

**Eigen kleurboek van de gebruiker:** "Bookberry Lane, knus kleurboek voor volwassenen en tieners", ISBN 9789465547381,
€ 16,99, 50 platen. Te koop bij [Brave New Books](https://shop.bravenewbooks.nl/nl-NL/book/22101975/bookberry-lane/PB) en
op Amazon. Het boek staat op een pennaam: noem die nooit in een video of post. Zeg in de video wel eerlijk dat het boek van
de gebruiker zelf is, en zet bij het posten "Reclame-inhoud, je eigen merk" aan. Houd de promo licht: één beeld van de kaft,
de grap gaat voor.

Views zoals ze op 21 december in het profielraster stonden (nieuwere cijfers in §7). Ep 1, 2 en 4 vielen buiten de
screenshot. Volgens de gebruiker staat op 21 december alles online behalve Legendarisch. Ep 17-24 zijn daarna
gemaakt, steeds voor de volgende dag (één video rond 12:30 en één rond 17:30-19:30).
De postdata staan in `GROEIPLAN.md`. Vraag de gebruiker welke al online staan voordat je het schema aanpast.

**Postschema dat nu klaarstaat** (stand 25 december; ep 21-25 staan al online):

| Wanneer | Video |
|---|---|
| do 24 dec 12:30 | ep 22 Wintersport met je ouders, deel 3: de skiles |
| do 24 dec rond 17:30 | ep 21 Kerstavond met Trump |
| vr 25 dec 12:30 | ep 23 Kerst met Elon Musk |
| vr 25 dec rond 17:30 | ep 24 Kerstdiner met Gordon Ramsay |
| za 26 dec 12:30 | ep 28 Trump neemt de Kerstmanlijn op |
| za 26 dec rond 17:30 | ep 29 De slimme bril |
| zo 27 dec 12:30 | ep 26 Rijexamen met een overvaller |
| zo 27 dec rond 17:30 | ep 27 Oma's illegale oliebollen |
| ma 28 dec rond 17:30 | ep 30 Kleurclub |
| wo 30 dec rond 17:30 | ep 32 Je ex appen om 00:01 |
| do 31 dec 12:30 | ep 14 Legendarisch (versie 3), de enige oudere die nog niet online staat |
| do 31 dec rond 20:30 | ep 33 Nieuwjaar in elke tijdzone |
| vr 1 jan 12:30 | ep 31 Je vader verbiedt alle telefoons |
| za 2 jan 12:30 | ep 34 Audi R8 (hyperrealistisch) |
| zo 3 jan 12:30 | ep 35 Verliefd op je collega |
| ma 4 jan rond 17:30 | ep 36 Je leidinggevende is 18 |

Verder is er na 4 jan nog niets gemaakt. Ideeën staan in §8 en in `GROEIPLAN.md`.

## 7. Advies dat al gegeven is (blijf daarbij)

- **Niet betalen voor views.**
  - De twee betaalde video's gaven samen ~17.000 views, maar maar 28 likes en 19 volgers.
  - Promoten alleen bij een video die zonder betalen al goed loopt, met als doel volgers of profielbezoeken.
- **Nederlands blijven.** Engels is besproken en de gebruiker wil het niet.
- **Volume:** 4-5 video's per week. Reken op 10-20 video's voordat het algoritme het kanaal snapt.
- **Posttijden (NL):** 12:00-13:00, 17:30-19:00 of 20:30-22:00. Koppel de tijd aan het verhaal waar dat kan.
- **Bij het posten:**
  - label "AI-gegenereerd" aanzetten;
  - het bijschrift bevat een vraag of tag-oproep ("Tag degene die...");
  - 3-6 hashtags, waaronder #herkenbaar en #fyp;
  - geen trending geluid nodig. Doet de gebruiker het toch: dat geluid op 5% en het origineel op 100%.
- **Na 48 uur:** vraag om screenshots uit TikTok Studio (kijkers na 2 s, gemiddelde kijktijd, verkeersbronnen
  "Voor jou", delen/opslaan). Stuur de volgende video's daarop bij.
- **De ex-video bleef op ~16 views hangen.** Gevraagd is om in TikTok Studio de verkeersbronnen en de accountstatus te
  checken. Die cijfers zijn nog niet binnen.
- Een video die goed loopt krijgt een **deel 2**. Reacties zijn gratis ideeën voor nieuwe video's.
- **Wat werkt (views op 21 december):**
  - De hits gaan over **familie of een gezagsfiguur** in een situatie die iedereen kent: wintersport met je ouders
    (32,8K), je vierde rijexamen (9,3K), oma wordt 80 (8,5K), je vader boekt zelf (4,5K).
  - Verhalen over vrienden en relaties scoren lager: Karin (3,8K), één biertje op maandag (1,8K),
    ben er over 5 min (1,7K), het buffet (848).
  - Werkende covertekst = **de situatie in 3-4 woorden**: "WINTERSPORT MET JE OUDERS", "JE VIERDE RIJEXAMEN",
    "OMA WORDT 80". Vragen of vage teksten ("WIE IS KARIN?!") werken minder.
  - Veel pingpong tussen de ouders, en de klap komt bij **jou** terecht.
  - Timing helpt: wintersport scoorde in de kerstvakantie.
  - Plaats de covertekst in het midden, op `y: 0.5` (zie §5, Overig).
  - Daarom is ep 16 een deel 2 van de wintersport-hit, met dezelfde familie en stemmen.
  - "Zelf geboekt" (ep 12, groene piste) haalde 4.500 views en is door de gebruiker offline gehaald: dat telt niet
    als succes. Mik op de hit-categorie (10K+).
- **TikTok Studio, Wintersport met je ouders (ep 11), na 31 uur:**
  - 34K weergaven, 97,9% via "Voor jou", 31 nieuwe volgers;
  - gemiddelde kijktijd 27,2 s (31% van 87 s), 20,4% kijkt hem helemaal af;
  - **de meeste kijkers haken af op 0:01; op 0:03 kijkt nog 54%.** Daarna is de lijn bijna vlak;
  - na ~18 uur kwam er een tweede golf views (TikTok duwt hem opnieuw).
  - Les: de eerste 1-3 seconden beslissen alles. Het eerste beeld (ep 11 opende met een rustige auto op de weg)
    moet het gekste beeld zijn, met een korte POV-tekst die je in één blik leest. Wie blijft na 3 s, kijkt door:
    80-90 seconden is dus prima.
- **TikTok Studio, Kerstboom met je vader (ep 17), ~3 uur na posten (di 22 dec 12:52):**
  - 22 weergaven, 1 like, 0 nieuwe volgers; het eerste uur 0 weergaven;
  - gemiddelde kijktijd 19,7 s (33% van 60 s), 19% kijkt hem helemaal af: net zo goed als de hit (31% en 20%);
  - les: de video houdt kijkers net zo goed vast, maar TikTok liet hem bijna niet zien. Net als de ex-video
    (bleef op ~16 hangen). Gevraagd om verkeersbronnen ("Voor jou") en de accountstatus te checken, en de video
    niet te verwijderen.
  - **Na een dag (23 dec): 902 views.** De trage start zei dus niks. Beoordeel een video pas na 24-48 uur.
- **Meting vrijdag 25 december, 18:21** (openbare TikTok-pagina's): 130 volgers, 6.466 likes.
  - Enzo Knol (ep 25): **6.169 views in 24 uur en 54 keer gedeeld**, onze snelste start van de laatste week.
  - Gourmetten 2.453 (50 u), Autorijden 2.011 (71 u), Kerstfoto 1.261 (57 u), Wintersport deel 2 5.462 (94 u, 33x gedeeld).
  - Elon 918 (7 u), Wintersport deel 3 907 (25 u), Trump 833 (34 u): buitenlandse beroemdheden vallen tegen.
    De gebruiker wil satire over bijvoorbeeld Trump wel blijven maken: koppel het aan actueel nieuws (zie `CLAUDE.md`, Welke onderwerpen).
  - Les: Nederlands nieuws van nu + familie wordt gedeeld. Vandaar ep 27 (vuurwerkverbod) en ep 26 (vervolg op de rijexamen-hit).
  - "Tag degene" levert geen reacties op; stel een vraag met een getal of een kant kiezen.
- **Profiel op woensdag 23 december, 16:35** (screenshots van de gebruiker; likes/views tussen haakjes):

  | Video | Online | Views | Likes | Reacties | Opgeslagen |
  |---|---|---|---|---|---|
  | Wintersport met je ouders (ep 11) | 3 d | **49,1K** (was 32,8K op 21 dec) | 3.499 (7,1%) | 16 | 150 |
  | Je vierde rijexamen (ep 10) | 3 d | ~11K (was 9,3K) | 488 (~4,4%) | 0 | 28 |
  | Zelf geboekt (ep 12 v2) | 2 d | 5.372 (staat weer online) | 174 (3,2%) | 1 | 7 |
  | Wintersport deel 2: de terugweg (ep 16) | 1 d | 4.913 | 297 (6,0%) | 0 | 20 |
  | Autorijden met je vader (ep 18) | 21 u | 1.807 | 86 (4,8%) | 1 | 5 |
  | All-in / Kan beter (ep 15) | 2 d | 1.259 (was 848) | 50 (4,0%) | 0 | 4 |
  | Kerstfoto met je moeder (ep 19) | 7 u | 1.123 | 58 (5,2%) | 0 | 2 |
  | Kerstboom met je vader (ep 17) | 1 d | 902 (was 22 na 3 uur) | 24 (2,7%) | 0 | 5 |
  | Gourmetten met je vader (ep 20) | net | 0 | | | |
  | Wie is Karin?! / Eén biertje / Ben er over 5 min | 4 d | (niet zichtbaar) | 168 / 68 / 52 | 0 / 2 / 0 | 16 / 8 / 3 |

  **Profiel op 24 december, 17:19** (118 volgers, 5.946 likes): Wintersport 49,7K, Rijexamen 11,2K, Zelf geboekt 5.438,
  Deel 2 5.220, Gourmetten 2.343, Autorijden 1.953, Over 5 min 1.820, All-in 1.284, Kerstfoto 1.222, Kerstboom 966,
  Trump 786 en Wintersport deel 3 400 (die twee staan nog geen dag online: pas na 24-48 uur beoordelen).

  "1e" bij reacties in de app = nog geen reacties. Lessen:
  - **Wintersport is het sterkste onderwerp:** drie van de vier best bekeken video's (49K, 5,4K, 4,9K), en deel 1
    groeit nog (+16K in twee dagen). Het is nu wintersportseizoen (kerstvakantie, daarna de krokusvakantie).
  - TikTok zet zoekwoorden boven de video's ("wintersport edits", "ski", "kerstboom", "autorijden"): de video's
    komen dus ook via **zoeken** binnen. Zet het zoekwoord in de POV-tekst, de cover en het bijschrift.
  - **Reacties zijn het zwakke punt:** 16 reacties op 49K views, bij de rest 0-2. "Tag degene die..." levert bijna
    niks op. Vraag in het bijschrift iets wat je met één woord of getal beantwoordt ("Hoeveel foto's hadden jullie
    nodig? 👇"), pin zelf een reactie met die vraag, en reageer op reacties (ook met een video).
  - **"Het is weer zover" slaat aan:** een kijker plakte het als sticker onder Zelf geboekt. Blijf ermee openen.
  - Kerstfoto had de snelste start van de week (1.123 in 7 uur). Familie in een kerstsituatie werkt.
  - Kerstboom heeft de laagste likes per view (2,7%). Mogelijk is het verhaal minder herkenbaar (wie zet de boom
    op het dak?) dan een kerstfoto of autorijden met je vader.
  - De views vallen op de cover over de onderste regel: covertekst voortaan op `y: 0.5` (Legendarisch is aangepast).
  - TikTok biedt promoten aan (6 euro voor ~9.300 weergaven). Advies blijft: niet doen (zie boven).

## 8. Openstaand

- **Eerst vragen** in een nieuwe sessie: hoe deden Trump (ep 21), Elon (ep 23) en Gordon (ep 24) het tegenover de
  familievideo's? Vraag om screenshots uit TikTok Studio (views, kijkers na 2 s, gemiddelde kijktijd, "Voor jou").
  Doen de bekende mensen het goed, maak er dan meer; zo niet, terug naar de familieformule (wintersport werkt
  het best, zie §7).
- Wil de gebruiker meer video's met bekende mensen, kies dan iemand die op social media veel bekeken wordt en een
  herkenbaar, publiek "ding" heeft dat in een kerst- of familiesituatie botst. Ideeën in dezelfde vorm ("Het is
  weer zover." + POV + de klap bij jou):
  - oud en nieuw met Elon Musk (hij koopt het vuurwerk en zet het op Mars);
  - wintersport met Gordon Ramsay (de après-ski-snack is "RAUW!");
  - een bekende influencer of streamer die het hele kerstdiner livestreamt, jij moet steeds "hallo chat" zeggen
    (kies een karikatuur van een type, geen echt persoon, als je twijfelt);
  - Trump deel 2 op oudejaarsavond ("het BESTE vuurwerk ooit", hij koopt de buurt).
  Elke keer: duidelijke karikatuur, gewone Nederlandse stem (nooit de echte stem nadoen), geen merknamen of logo's,
  label "AI-gegenereerd".

- Feedback van de gebruiker op verteller Rachid (ep 10-24) is nog niet binnen. De views wel (zie §6 en §7).
  De cijfers uit TikTok Studio van ep 11 staan in §7. Vraag na 48 uur om dezelfde screenshots van ep 16.
- Volgende ideeën in de familieformule staan in `GROEIPLAN.md`.
- Ep 12, 13 en 14 zijn opnieuw gemaakt (versie 2) na de feedback "saai en niet leuk om af te kijken". Alle drie
  openen nu met het gekste beeld en hebben om de paar seconden een klapper. Het verschil in views tussen v1 en v2
  is nog niet bekend.
- Ideeën die nog in het schema staan:
  - kerstcadeau van je schoonmoeder;
  - goede voornemens (dag 1 sportschool);
  - eerste werkdag na de vakantie.
- Meer ideeën staan in `GROEIPLAN.md` ("Ideeën-voorraad").
- Vraagt de gebruiker om "nog een video": schrijf zelf een verhaal volgens de regels hierboven en maak hem helemaal af.
  Lever video, cover, posttekst en posttijd, zonder eerst tussenvragen te stellen.
