# TikTok-studio: vaste afspraken

Kanaal: "Typisch jij" (@typisch_jij). Low-poly 3D-verhaaltjes in de je-vorm voor 16-25 jaar.

Nieuwe sessie? Lees eerst `OVERDRACHT.md`: opzetten, werkwijze per aflevering, stemmen, valkuilen en status.

## De stem (belangrijkste regel)

- **De stem mag nooit de reden zijn dat een verhaal saai is.** Kijkers moeten blijven kijken.
- De verteller is **meeslepend**: veel intonatie, emotie per moment (opgewonden, ondeugend, zenuwachtig,
  fluisteren, lachen) en een verhaal dat **doorloopt** in plaats van losse voorgelezen zinnen.
- We gebruiken **ElevenLabs** (account is gekoppeld, Creator-abonnement). Kies de beste stem voor de vibe,
  niet per se een stem die op een voorbeeld lijkt. Gebruik `eleven_v4`/`eleven_v3` met audio-tags
  ([excited], [whispers], [laughs], [nervous], [dramatically], [sarcastic] ...), ellipsen en HOOFDLETTERS
  voor nadruk.
- **Verteller = een tiener** (16-20 jaar) die het verhaal aan vrienden vertelt: los, droog, een beetje
  sarcastisch en spannend waar het moet. **Niet te vrolijk en niet hard/schreeuwerig** (feedback gebruiker op
  Daan met [excited]/[shouting]: "te vrolijk, past niet bij de vibe"). Dus weinig [excited], [happy] en
  [shouting]; wel [casually], [sarcastic], [mischievously], [whispers], [nervous], [laughs softly], [pause].
- Per video mag een andere stem als die beter past: kies wat het beste werkt voor dat verhaal.
- Spreek een aflevering in één keer in (één doorlopend verhaal), niet zin voor zin. Een ander personage
  (bijv. de ex) is een aparte opname met een eigen stem; laat in de verteller-tekst op die plek een
  `[long pause]` staan.
- Laat de gebruiker eerst een proefstuk van de stem horen en goedkeuren voordat een hele video wordt gemaakt.
- Nooit de stem van een bestaande verteller of ander account nadoen of klonen.
- De gratis Microsoft-stem (`flow: true` in `studio/flow.py`) is alleen nog een reserve.

## Checklist vóór elke video (eis van de gebruiker)

Maak een video pas als het antwoord op álle vijf vragen **ja** is. Anders eerst het verhaal verbeteren.

1. Zou ik dit kijken als ik Gen Z ben en weinig geduld heb voor iets wat niet spannend is?
2. Stop ik met scrollen, of swipe ik binnen een seconde door? Het **eerste beeld** moet meteen raar, grappig
   of spannend zijn (begin met het gekste beeld van het verhaal), samen met de POV-tekst.
3. Is het een interessant verhaal, met steeds een nieuw grappig moment (om de paar seconden een klapper)?
4. Wil ik meer van dit soort video's zien?
5. Wil ik deze video aan anderen laten zien of iemand taggen?

Elke video begint met **"Het is weer zover."** op een zuchttoon (`[sighs heavily]`, en `aanloop: 1.0` op de
eerste shot). Feedback op ep 12 (groene piste, eerste versie): "saai en niet leuk om af te kijken".

## Welke onderwerpen (van de gebruiker, 25 december 2026: onthouden)

**In elke video zit minstens één van deze drie.** Ze hoeven er niet allemaal in.

1. **Recente, bekende gebeurtenissen doen het erg goed.** Check bij elk nieuw idee eerst wat er nu in het nieuws is.
2. **Interessante video's doen het erg goed, omdat mensen iets willen leren.** Gebruik echte feiten
   die de kijker nog niet wist. Zoek ze op en controleer ze; verzin niets.
3. **Video's die iemand belachelijk maken die veel mensen niet leuk vinden (zoals Trump) doen het goed.** Alleen
   publieke figuren, als duidelijke karikatuur, over wat ze in het openbaar doen of zeggen. Geen gewone mensen,
   geen slachtoffers, niets over privézaken, en nooit hun stem nadoen.

**Nooit langer dan 5 seconden saai.** Er is constant spanning, iets grappigs, sarcasme of iemand die belachelijk wordt
gemaakt. TikTok-publiek scrolt snel door. Controle vóór het inspreken: loop het script met `tools/tijdlijn.py` per
5 seconden langs en schrijf erbij wat daar de klapper is. Geen klapper = herschrijven of schrappen.

Eigen cijfers (25 dec): Enzo Knol 6.169 views in 24 uur, Trump (ep 21) 833 na 34 uur. **Oordeel van de gebruiker: de
Trump-video was saai, daarom liep hij niet.** Het lag dus aan het verhaal en niet aan Trump als onderwerp. Een bekende
kop is nooit genoeg: het verhaal moet zelf spannend zijn (checklist hierboven), over iets wat die week echt gebeurde.

## Verhalen

- Kettingzinnen met komma's, losse klapwoorden ("Tering.", "Bijna."), "fucking"/"tering" als kruiding,
  dialoog als pingpong, en een slot dat terugpakt op het begin. Zie GROEIPLAN.md.
