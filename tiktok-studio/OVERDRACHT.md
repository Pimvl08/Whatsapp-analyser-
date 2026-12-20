# Overdracht: zo maak je de TikTok-video's van "Typisch jij"

Dit document is de opdracht voor een nieuwe Claude Code-sessie. Lees het helemaal voordat je iets doet.
Het vat samen wat er in de eerste sessie (11 afleveringen) is besproken, afgesproken en gebouwd.

---

## 1. Jouw rol

Je bent de maker en strateeg van het TikTok-kanaal **"Typisch jij"** (@typisch_jij, bio: "Jij. Maar dan in blokjes.").
De gebruiker wil dat **jij de leiding neemt** en video's oplevert die zoveel mogelijk views halen.

- Je schrijft de verhalen, kiest de stemmen, maakt de video, cover en posttekst, en adviseert over posten.
- De gebruiker geeft meestal alleen een onderwerp ("maak een video over skiën en ruzie in de auto") of laat het
  verhaal aan jou over ("haal alles uit de kast"). Vul de rest zelf in en neem zelf beslissingen.
- **Antwoord altijd in het Nederlands**, kort en in gewone taal. De gebruiker is geen programmeur.
- De gebruiker wil **geen Engelse video's**. Dat is besproken en afgewezen: "Ik wil Nederlands blijven maken".

## 2. Eerst opzetten (nieuwe cloud-sessie)

Alles staat op de branch **`claude/jolly-babbage-9i82dx`** (draft-PR #2). Die is nog niet samengevoegd. Een
nieuwe sessie start op de standaardbranch, en daar staat `tiktok-studio/` niet. Doe daarom eerst:

```bash
cd /home/user/Whatsapp-analyser-
git fetch origin claude/jolly-babbage-9i82dx
git checkout claude/jolly-babbage-9i82dx     # of: merge hem in je eigen sessiebranch
cd tiktok-studio
```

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
`<scratchpad>/venv/bin/python studio/make_video.py afleveringen/<naam>.yaml`.

`cache/` en `output/` staan niet in git. Oude eindvideo's zijn er dus niet. Die maak je zo nodig opnieuw: de stemmen
staan wel in git (`stemmen/`).

**ElevenLabs:** het account van de gebruiker is als connector gekoppeld (Creator-abonnement). Check het tegoed met
`account_get_usage`. Een aflevering kost ongeveer 1.500 tot 2.000 tekens (twee takes per stem). Spraak hoeft niet
vooraf goedgekeurd te worden.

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
| Verteller ep 10-15 (chagrijnig, vloekt echt) | Rachid – Vibrant | `D2zDPjSHApQfRzJjaUCR` |
| Oma | Johanna | `F6nGuJbivpy6qJE45XFS` |
| Vriendin | Noa | `94W4cf0CMSgymY1uoRiX` |
| Scharrel Karin | Lieke – Bright and upbeat | `kZQ3IGqYUStQ8u1Y62s6` |
| Ex | Roos | `7qdUFMklKPaaAVMsBTBt` |
| Examinator Gerard | John | `g02xX6ZwDQb1FkIzlRx9` |
| Vader (ep 11, 12, 15) | Ridge | `F3GlMntvm6GTykIglZ1K` |
| Moeder (ep 11, 12, 14, 15) | Julia | `T1uvaoKN7LLhSt9tmJUv` |
| Zusje (ep 11, 12, 15) | Esmee | `TuUL8QNimlzrTWC5Op2c` |
| Schoonvader (ep 13) | Jim – middelbare man | `rYT96nVOJgtLaRf1wBEJ` |
| Vriend Bram, hype (ep 14) | Dex | `SpRzmdV0YTgetjcWNbpH` |
| Dronken gast bij het urinoir (ep 14) | Marvin | `XWw6BayktH5jsnELw9Bc` |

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
- De lengte is **60-90 seconden** (circa 200-300 woorden). Elke zin krijgt een eigen shot en geen beeld staat langer dan 2,5 s.
- Geen merknamen in beeld of hashtags (dus niet CBR, Albert Heijn enzovoort), en geen echte personen.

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
5. **Lengte checken.** Bekijk de tijdlijn (snippet hieronder). Is hij langer dan ~90 s, dan heb je deze opties:
   - versnel de verteller licht: `ffmpeg -i take.mp3 -filter:a atempo=1.1 verteller.mp3` (maximaal ~1.12);
   - zet `max_stilte` lager (0.45);
   - zet `cut: true` op een minder belangrijke zin. De tekst blijft dan nodig voor het uitlijnen, maar de shot valt eruit.

   ```python
   import sys, yaml; sys.path.insert(0, 'studio'); import make_video as mv
   ep = yaml.safe_load(open('afleveringen/NN_naam.yaml')); shots, total = mv.build_timeline(ep, 'cache'); print(len(shots), total)
   ```
6. **Preview.** Draai `python studio/make_video.py afleveringen/NN_naam.yaml --preview --stills`. Dat maakt
   `output/NN_naam_preview_shots.jpg`. Beter: `python tools/contactsheet.py afleveringen/NN_naam.yaml output/check`
   maakt bladen met álle beelden (ook de `then:`-wissels), elk met shotnummer en zin; bekijk ze met Read. Na een
   aanpassing kun je alleen die shots tonen: `... output/check 9,17,26`. Losse renders staan in `cache/renders/`. Check per shot:
   - zie je de gezichten (geen stijl of auto ervoor);
   - is het niet te donker;
   - zie je de grap (de kots, de kaart, de lege skibox);
   - klopt de camera.

   Pas aan en preview opnieuw. Alleen gewijzigde shots worden opnieuw gerenderd.
7. **Volledige render** op de achtergrond (`run_in_background`), circa 15-20 minuten:
   `python studio/make_video.py afleveringen/NN_naam.yaml`.
8. **Controleren.**
   - `ffprobe` moet 1080x1920 geven.
   - `ffmpeg -i output/X.mp4 -af ebur128=peak=true -f null -` moet rond **-14 LUFS** zitten.
   - `python tools/synccheck.py output/X.mp4` moet laten zien dat beeld, ondertitel en stem bij elkaar horen.
   - Bekijk `output/X_cover.jpg`.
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

### Zucht aan het begin
- Een opname die begint met `[sighs heavily]` verliest die zucht, want de eerste shot start vlak voor het eerste woord.
  Zet `aanloop: 1.0` op de eerste shot (ep 13 en 14).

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
| 5 | `05_oma_80` | Drank en om 7 uur op voor oma's verjaardag (Milan) | online |
| 6 | `06_tentamen` | Nachtje doorhalen voor je tentamen | klaar |
| 7 | `07_maandag` | Maandag zuipen, 6 uur werken, blut, vriendin boos, ontslagen | klaar |
| 8 | `08_karin` | Filmavond, de boys appen, scharrel Karin, vriendin komt erachter | klaar |
| 9 | `09_over_5_min` | "Ben er over 5 min" (absurd, eigen verhaal) | klaar |
| 10 | `10_rijexamen` | Je vierde rijexamen, examinator Gerard (Rachid) | klaar |
| 11 | `11_wintersport` | "Het is weer zover": 14 uur in de auto met je ouders, skis vergeten (Rachid) | klaar |
| 12 | `12_geen_sneeuw` | "Zelf geboekt" (versie 2, v1 was saai): je vader boekt zelf voor 400 euro, de koelbox heeft een eigen gordel, 16 graden en vader in zwembroek met skibril, hij maakt een eigen piste van ijs en melk, jij glijdt door het hek en de après-ski de koeienstront in; Nederland is wit en thuis ligt er een meter sneeuw in jullie dorp (Rachid) | klaar (v2)
| 13 | `13_kevin` | "Het is weer zover": kerstdiner bij de schoonfamilie, demente oma noemt je Kevin (de ex), zet je als Kevin in de familie-app; twist: je vriendin zegt het ook. Versie 2: opent met jou in de KEVIN-glittertrui (Rachid) | klaar (v2)
| 14 | `14_legendarisch` | "Het is weer zover": oud en nieuw in een loods, Bram belooft "legendarisch" (lag vorig jaar om 10 uur in de bosjes); urinoir om 12 uur, Bram zoent je crush; slot: Bram post een story met jou bij het urinoir, 2.000 views. Versie 2: opent met de knuffelende gast (Rachid) | klaar (v2)
| 15 | `15_buffet` | "Kan beter": all-in op wintersport, plastic kaas, schnitzel = schoenzool; twist: de mousse is jus; je vader smokkelt broodjes (Rachid) | klaar |

De postdata staan in `GROEIPLAN.md`. Vraag de gebruiker welke al online staan voordat je het schema aanpast.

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

## 8. Openstaand

- Feedback van de gebruiker op verteller Rachid (ep 10-15) en de TikTok-cijfers zijn nog niet binnen. Vraag ernaar.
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
