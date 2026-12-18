# TikTok Wrapped: het rapport

Een interactieve "Wrapped" voor je TikTok-jaar, als Nederlands schoolrapport. De
gebruiker levert zijn eigen TikTok-data-export in, en scrollt daarna (net als op
TikTok) door ruim twintig schermen met stats. Elk scherm is een "vak" met een
cijfer in rode pen, echte voorbeelden uit de data en een roast.

Alles draait in de browser. Er is geen backend; de Content-Security-Policy in
`public/_headers` verbiedt de pagina zelfs om data ergens heen te sturen.

## Wat er in zit

- **Upload**: het ZIP-bestand van TikTok (JSON- of TXT-export), of losse
  `user_data_tiktok.json`. Uitpakken en parsen gebeurt in een Web Worker.
- **Flexibele parser** (`src/lib/normalize.ts`): TikTok verandert de
  sleutelnamen geregeld ("Activity" vs "Your Activity", "Date" vs "date",
  "Video Browsing History" vs "Watch History"). De parser loopt de hele boom af
  en herkent lijsten aan hun pad.
- **Stats** (`src/lib/stats.ts`): video's, geschatte kijktijd, piekuur, nachtelijk
  kijken, langste sessie, zwartste dag, reeks dagen, herbekeken video's, duim-km,
  likes, opgeslagen video's, zoektermen (incl. 3-uur-'s-nachts), reacties,
  gedeelde video's, DM's, volgers, eigen posts, munten/cadeautjes, advertentie-
  interesses, logins. Per periode (alles of per jaar).
- **Roasts** (`src/lib/roast.ts`): teksten per niveau, zoekterm-categorieën
  (eten, gym, liefde, brainrot, "hoe stop ik met scrollen"...), cijfers per vak
  en een eindprofiel.
- **Interactie**: gok-slider, quiz over je meest gezochte term, flipkaarten met
  nachtelijke zoekopdrachten, houd-ingedrukt-onthulling, sleepbare reactie-
  briefjes, aanraakbare 24-uursklok, dubbel-tik-hartjes, een "Nee"-knop die
  wegrent, geluid (WebAudio) en trillen, emoji-regen en een stempel op het
  eindrapport.
- **Delen**: het eindrapport als staande PNG (1080×1920) via de deel-functie van
  de telefoon of als download. Met het oog-icoon vervaag je namen en zoektermen
  voor screenshots.
- **Demo**: "Eerst de demo bekijken" genereert een nep-export in het echte
  formaat, die door dezelfde parser gaat.

## Lokaal draaien

```bash
cd tiktok-wrapped
npm install
npm run dev       # ontwikkelserver
npm run build     # productie-build naar dist/
npm run preview   # bekijk de build lokaal
```

## Op Netlify zetten

**Via Git (aanbevolen):** maak in Netlify een nieuwe site van deze repository en
zet **Base directory** op `tiktok-wrapped`. De rest (build command
`npm run build`, publish `dist`) komt uit `netlify.toml`.

**Zonder Git:** draai `npm run build` en sleep de map `dist/` naar
<https://app.netlify.com/drop>. De headers uit `_headers` gaan mee.

## Data opvragen bij TikTok

Profiel → ☰ → Instellingen en privacy → Account → Je gegevens downloaden →
"Alle gegevens", formaat **JSON** → aanvragen. Na een paar uur (soms dagen) staat
het bestand klaar onder "Gegevens downloaden".

## Aannames

- Tijden in de export zijn UTC en worden omgerekend naar de tijdzone van het
  apparaat.
- Kijktijd = de tijd tussen twee video's in je kijkgeschiedenis, maximaal 3
  minuten per video (daarna nemen we 25 seconden aan).
- Duimwerk = 8 cm per video. Munten ≈ €0,011 per stuk.

Onofficieel fanproject, niet verbonden aan TikTok of ByteDance.
