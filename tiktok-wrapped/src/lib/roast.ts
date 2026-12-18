// Alle teksten van de docent die er klaar mee is.
// **dubbele sterretjes** worden in de UI een markeerstift-streep.

import type { Stats } from './stats'
import { pickOne, type Rng } from './rng'
import { dateLong, duration, hhmm, hourLabel, nf, nf1, nfx, pct } from './format'

export interface Verdict {
  vak: string
  grade: number | null
  remark: string
}

export interface Roast {
  lines: string[]
  note: string
  verdict: Verdict
}

const r1 = (n: number) => Math.round(n * 10) / 10
const clamp = (n: number, a: number, b: number) => Math.min(b, Math.max(a, n))

/** Cijfer tussen gGood en gBad, lineair geschaald tussen een "goede" en "slechte" waarde. */
function scale(v: number, good: number, bad: number, gGood = 9, gBad = 1.5) {
  const x = clamp((v - good) / (bad - good), 0, 1)
  return r1(gGood + (gBad - gGood) * x)
}
function scaleLog(v: number, good: number, bad: number, gGood = 9, gBad = 1.5) {
  return scale(Math.log10(Math.max(v, 0.01)), Math.log10(good), Math.log10(bad), gGood, gBad)
}

// ---------------------------------------------------------------------------
// Zoek-categorieën: herkenbare onderwerpen met een eigen roast

export interface SearchCategory {
  key: string
  re: RegExp
  line: (n: number, example: string) => string
}

export const SEARCH_CATEGORIES: SearchCategory[] = [
  { key: 'quit', re: /stop(pen)? met scroll|minder (op )?(je |mijn )?telefoon|screen ?time|schermtijd|verslaafd|verslaving|digital detox|how to stop scrolling/i, line: (_n, ex) => `Je zocht **"${ex}"**. Op TikTok. Dat is "hoe stop ik met roken" googlen met een sigaret in je mond.` },
  { key: 'brainrot', re: /skibidi|brainrot|sigma|gyatt|fanum|ohio|mewing|\baura\b|six seven|\b67\b|tralalero|tung tung/i, line: (_n, ex) => `Je zocht letterlijk naar **"${ex}"**. Je brein is officieel gefrituurd. Extra krokant.` },
  { key: 'love', re: /\bex\b|crush|rizz|\bdate|relatie|liefde|tinder|zoenen|flirt|verliefd|vriendin|vriendje|situationship|love/i, line: (n, ex) => `**${nf(n)}** keer gezocht naar liefde, zoals **"${ex}"**. TikTok is geen datingcoach. En jij bent geen goede leerling.` },
  { key: 'food', re: /recept|eten|pasta|airfryer|koken|chocola|taart|snack|mcdonald|kfc|pizza|sushi|ramen|dubai|brownie|ontbijt|lunch|avondeten/i, line: (n, ex) => `**${nf(n)}** keer naar eten gezocht (**"${ex}"**). Recepten kijken is geen koken. Het is ASMR voor mensen met honger.` },
  { key: 'gym', re: /gym|sixpack|six pack|workout|fitness|afvallen|\babs\b|spieren|calorie|protein|eiwit|bulk|cut|hardlopen/i, line: (n, ex) => `**${nf(n)}** zoekopdrachten over sporten, zoals **"${ex}"**. De enige spier die je hebt getraind is je duim.` },
  { key: 'money', re: /rijk|geld|crypto|bitcoin|beleggen|invest|side ?hustle|passief inkomen|money|trading|aandelen/i, line: (n, ex) => `**${nf(n)}** keer gezocht hoe je aan geld komt (**"${ex}"**). Spoiler: niet door te zoeken hoe je aan geld komt.` },
  { key: 'study', re: /studie|tentamen|toets|huiswerk|school|leren|productief|focus|examen|concentratie|studeren/i, line: (n, ex) => `Je zocht **${nf(n)}** keer naar dingen als **"${ex}"**. Op TikTok. Tijdens het leren, neem ik aan. Snap je het zelf nog?` },
  { key: 'sleep', re: /slaap|\bmoe\b|insomnia|wakker|slapen|nachtrust|melatonine/i, line: (n, ex) => `**${nf(n)}** keer gezocht naar slaap, zoals **"${ex}"**. We hebben een theorie waarom je moe bent. Hij begint met Tik.` },
  { key: 'beauty', re: /skincare|make-?up|glow ?up|kapsel|outfit|nagels|aesthetic|parfum|haar|serum/i, line: (n, ex) => `**${nf(n)}** keer glow-up-content gezocht (**"${ex}"**). De glow-up is in de zoekbalk blijven hangen.` },
  { key: 'pets', re: /\bkat|\bhond|puppy|kitten|\bcat\b|\bdog\b|hamster|konijn|kattenvideo/i, line: (n, ex) => `**${nf(n)}** keer naar dieren gezocht (**"${ex}"**). Dit is het enige in dit rapport waar je géén onvoldoende voor krijgt.` },
  { key: 'sport', re: /voetbal|ajax|psv|feyenoord|verstappen|\bf1\b|messi|ronaldo|\bnba\b|darts|oranje/i, line: (n, ex) => `**${nf(n)}** keer sport gezocht (**"${ex}"**). Vanaf de bank. Met chips. Topsporter.` },
  { key: 'gaming', re: /minecraft|fortnite|roblox|\bgta\b|fifa|\bfc ?2\d|valorant|gaming|\bcod\b|clash|brawl/i, line: (n, ex) => `**${nf(n)}** keer gaming gezocht (**"${ex}"**). Je kijkt hoe anderen gamen in plaats van zelf. Uitstelgedrag in het kwadraat.` },
  { key: 'shopping', re: /kopen|korting|sneakers|shein|temu|zara|labubu|uitverkoop|\bbol\b|stanley|dupe/i, line: (n, ex) => `**${nf(n)}** keer naar spullen gezocht (**"${ex}"**). Je bankrekening scrolt met je mee. Huilend.` },
]

export function searchCategories(s: NonNullable<Stats['searches']>) {
  const res: { key: string; count: number; example: string; line: string }[] = []
  for (const cat of SEARCH_CATEGORIES) {
    const hits = s.all.filter((x) => cat.re.test(x.term))
    if (!hits.length) continue
    // Het meest gezochte voorbeeld binnen de categorie
    const counts = new Map<string, number>()
    for (const h of hits) counts.set(h.term.toLowerCase(), (counts.get(h.term.toLowerCase()) ?? 0) + 1)
    const example = [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0]
    res.push({ key: cat.key, count: hits.length, example, line: cat.line(hits.length, example) })
  }
  // quit en brainrot zijn altijd het grappigst, dus die eerst
  const prio = (k: string) => (k === 'quit' ? 2 : k === 'brainrot' ? 1 : 0)
  return res.sort((a, b) => prio(b.key) - prio(a.key) || b.count - a.count)
}

// ---------------------------------------------------------------------------

export function roastIntro(s: Stats, rng: Rng): { lines: string[]; note: string } {
  const lines: string[] = []
  if (s.profile.bio) {
    lines.push(pickOne(rng, [
      'Eerst even je bio voorlezen. Hardop. Voor de klas.',
      'We beginnen bij je bio. Je dacht dat niemand die las. Klopt. Tot nu.',
    ]))
  }
  return { lines, note: pickOne(rng, ['zucht.', 'daar gaan we', 'oh nee']) }
}

export function roastCount(s: Stats, rng: Rng): Roast {
  const w = s.watch!
  const lines = [`Dat is **${nf(w.perDay)} video's per dag**. Gemiddeld. Elke dag. Ook op je verjaardag.`]
  if (w.perDay > 300) lines.push(pickOne(rng, ['Er zijn mensen die minder stappen per dag zetten dan jij video\'s kijkt.', 'Je duim verdient een vakbond.']))
  else if (w.perDay > 120) lines.push(pickOne(rng, ['Dat is geen hobby meer. Dat is een bijbaan zonder salaris.', 'Je For You-pagina kent je beter dan je moeder.']))
  else if (w.perDay > 40) lines.push(pickOne(rng, ['Net genoeg om "ik zit er eigenlijk niet zo veel op" te zeggen. Liegen kan je wel.', 'Gematigd verslaafd. Een soort lightversie van een probleem.']))
  else lines.push(pickOne(rng, ['Eerlijk? Dat valt mee. Heb je wel een telefoon, of leen je die?', 'Weinig. Verdacht weinig. Heb je een tweede account?']))
  return {
    lines,
    note: w.perDay > 120 ? pickOne(rng, ['echt??', 'help', 'nee.']) : 'oké…',
    verdict: { vak: 'Rekenen', grade: scaleLog(w.perDay, 15, 600, 9.5, 1.2), remark: `${nf(w.perDay)} video's per dag` },
  }
}

export function guessRoast(guess: number, actual: number, rng: Rng): string {
  const ratio = guess / actual
  if (ratio < 0.35) return pickOne(rng, [`Je gokte **${nf(guess)}**. Ontkenning is fase één. Welkom.`, `**${nf(guess)}**? Schattig. Je zat er ${nf(actual - guess)} naast.`])
  if (ratio < 0.8) return pickOne(rng, [`Je gokte **${nf(guess)}**. Net te laag. Je dacht dat je beter was dan dit.`, `**${nf(guess)}** gegokt. Een beetje optimistisch over jezelf, hè?`])
  if (ratio <= 1.25) return pickOne(rng, [`Je gokte **${nf(guess)}**. Bijna precies goed. Je kent jezelf. Dat maakt het eigenlijk erger.`, `**${nf(guess)}**. Bijna raak. Je wist het dus al die tijd.`])
  return pickOne(rng, [`Je gokte **${nf(guess)}**, nog meer dan het echt was. Je hebt jezelf al opgegeven.`, `**${nf(guess)}** gegokt. Zelfkennis: 10. Zelfbeheersing: 2.`])
}

export interface Comparison { emoji: string; value: string; label: string }

const cmp = (n: number) => (n >= 10 ? nf(n) : nfx(n))

export function timeComparisons(minutes: number): Comparison[] {
  const all: Comparison[] = [
    { emoji: '🎬', value: cmp(minutes / 194), label: 'keer Titanic, inclusief zinkend schip' },
    { emoji: '🚆', value: cmp(minutes / 255), label: 'keer met de trein van Groningen naar Maastricht' },
    { emoji: '📚', value: cmp(minutes / 360), label: 'boeken die je had kunnen lezen' },
    { emoji: '🚗', value: cmp(minutes / 2400), label: 'keer alle rijlessen voor je rijbewijs' },
    { emoji: '🎓', value: cmp(minutes / (28 * 60)), label: 'studiepunten (ECTS) aan studie-uren' },
    { emoji: '😴', value: cmp(minutes / 480), label: 'volledige nachten slaap' },
  ]
  return minutes < 600 ? all.filter((c) => c.emoji !== '🚗' && c.emoji !== '🎓').slice(0, 4) : [all[0], all[1], all[5], all[3]]
}

export function roastTime(s: Stats, rng: Rng): Roast {
  const w = s.watch!
  const mpd = w.minutesPerDay
  const lines = [`Dat is ongeveer **${duration(mpd)} per dag**. Elke dag weer.`]
  if (mpd > 180) lines.push(pickOne(rng, ['Je telefoon heeft meer van je gezien dan je familie.', 'Dat is een fulltime baan. Onbetaald. En je baas is een algoritme.']))
  else if (mpd > 90) lines.push(pickOne(rng, ['Dat is een parttime baan met slechte arbeidsvoorwaarden en geen pensioen.', 'Elke dag een hele film. Alleen zonder verhaal, in stukjes van 15 seconden.']))
  else if (mpd > 30) lines.push(pickOne(rng, ['Elke dag een aflevering van een serie, maar dan zonder plot.', 'Niet extreem. Wel genoeg om een taal te leren. Je leerde "skibidi".']))
  else lines.push(pickOne(rng, ['Dat valt mee. We zijn bijna teleurgesteld.', 'Weinig. Ga je ons vertellen dat je ook boeken leest?']))
  return {
    lines,
    note: mpd > 90 ? pickOne(rng, ['gras. aanraken.', 'bel je moeder', 'oei']) : 'hm.',
    verdict: { vak: 'Tijdmanagement', grade: scale(mpd, 10, 150, 9.5, 1), remark: `${duration(mpd)} per dag` },
  }
}

export function roastClock(s: Stats, rng: Rng): Roast {
  const w = s.watch!
  const h = w.peakHour
  let line: string
  if (h < 5) line = `Je piekuur is **${hourLabel(h)}**. 's Nachts. Je bent geen nachtbraker, je bent een vleermuis met wifi.`
  else if (h < 9) line = `Je piekuur is **${hourLabel(h)}**. Ogen nog dicht, duim al wakker. Wie heeft je dit aangeleerd?`
  else if (h < 12) line = `Je piekuur is **${hourLabel(h)}**. Midden in de ochtend. Je docent of baas zou dit graag even lezen.`
  else if (h < 17) line = `Je piekuur is **${hourLabel(h)}**. Prime time voor school of werk. Ik zeg niks. Ik schrijf het alleen op.`
  else if (h < 21) line = `Je piekuur is **${hourLabel(h)}**. Rond etenstijd. Je eet met één hand en scrolt met de andere. Gezellig voor iedereen aan tafel.`
  else line = `Je piekuur is **${hourLabel(h)}**. "Nog één video en dan ga ik slapen." Ja hoor.`
  const quiet = w.hours.indexOf(Math.min(...w.hours))
  const lines = [line, `Het enige uur waarop je TikTok met rust laat: **${hourLabel(quiet)}**. Waarschijnlijk omdat je dan eindelijk slaapt.`]
  const nightPenalty = w.nightShare * 20
  const grade = r1(clamp((h >= 9 && h < 21 ? 6.5 : h >= 21 ? 4.5 : 3) - nightPenalty + rng() * 0.6, 1, 9))
  return { lines, note: h >= 21 || h < 5 ? 'ga slapen' : 'mm-hm', verdict: { vak: 'Biologie', grade, remark: `piekuur ${hourLabel(h)}` } }
}

export function roastNight(s: Stats, rng: Rng): Roast {
  const w = s.watch!
  const lines: string[] = [`Dat is **${pct(w.nightShare)}** van alles wat je keek. Tussen middernacht en vijf uur.`]
  if (w.latestNight) {
    lines.push(`Record: **${dateLong(w.latestNight.t)}**, om **${hhmm(w.latestNight.t)}** zat je nog te kijken. De vogels waren al wakker. Jij nog steeds.`)
  }
  lines.push(w.nightShare > 0.15
    ? pickOne(rng, ['Je slaapritme heeft zelf therapie nodig.', 'Je kussen heeft je als vermist opgegeven.'])
    : w.nightShare > 0.05
      ? pickOne(rng, ['Niet elke nacht. Maar vaak genoeg om je wallen een eigen postcode te geven.', 'Je bent niet verslaafd, je bent "gewoon nog even aan het chillen". Om 03:00.'])
      : pickOne(rng, ['Valt mee. Je slaapt echt. Bijna verdacht gezond.', 'Je gaat op tijd slapen. Wie ben jij? Een volwassene?']))
  return {
    lines,
    note: w.nightShare > 0.05 ? pickOne(rng, ['GA. SLAPEN.', 'wallen!!', 'zie mij na de les']) : 'netjes',
    verdict: { vak: 'Gedrag', grade: scale(w.nightShare, 0.01, 0.25, 9, 1.2), remark: `${pct(w.nightShare)} na middernacht` },
  }
}

export function roastNightSearch(s: Stats, rng: Rng): Roast {
  const n = s.searches!.night.length
  return {
    lines: [
      `**${nf(n)}** zoekopdrachten tussen middernacht en vijf uur 's nachts. Draai ze om. Als je durft.`,
      pickOne(rng, ['Het universum heeft geen antwoord op deze vragen. TikTok ook niet.', 'Dit is wat er in je hoofd gebeurt als niemand kijkt. Wij keken wel.']),
    ],
    note: pickOne(rng, ['diep.', 'filosoof hoor', 'gaat het?']),
    verdict: { vak: 'Filosofie', grade: scale(n, 1, 60, 7, 2), remark: `${nf(n)} vragen om 3 uur 's nachts` },
  }
}

export function roastBinge(s: Stats, rng: Rng): Roast {
  const w = s.watch!
  const lines: string[] = []
  const ls = w.longestSession
  if (ls) {
    lines.push(`Je langste sessie: van **${hhmm(ls.start)}** tot **${hhmm(ls.end)}**. **${nf(ls.count)} video's**, ${duration(ls.minutes)} zonder echte pauze.`)
  }
  if (w.streak.days > 6) lines.push(`En **${nf(w.streak.days)} dagen achter elkaar** TikTok geopend. Dat is langer dan de meeste relaties in je For You-pagina.`)
  lines.push(pickOne(rng, ['Wat gebeurde er die dag? Nee, laat maar. We willen het niet weten.', 'Ergens die dag heeft iemand je geroepen voor het eten. Je reageerde niet.', 'Die dag ging je toilet-bezoek gemiddeld 40 minuten duren. We weten genoeg.']))
  return {
    lines,
    note: pickOne(rng, ['wat?!', 'water drinken', '???']),
    verdict: { vak: 'Geschiedenis', grade: scale(ls?.minutes ?? 0, 20, 360, 9, 1.4), remark: ls ? `sessie van ${duration(ls.minutes)}` : '' },
  }
}

export interface Milestone { meters: number; label: string }
export const MILESTONES: Milestone[] = [
  { meters: 105, label: 'een voetbalveld' },
  { meters: 400, label: 'een rondje atletiekbaan' },
  { meters: 3200, label: 'een rondje Vondelpark' },
  { meters: 5000, label: 'een 5K-hardloopwedstrijd' },
  { meters: 16100, label: 'de hele Dam tot Damloop' },
  { meters: 20000, label: 'Amsterdam → Haarlem' },
  { meters: 32000, label: 'de hele Afsluitdijk' },
  { meters: 42195, label: 'een marathon' },
  { meters: 57000, label: 'Amsterdam → Den Haag' },
  { meters: 120000, label: 'Amsterdam → Eindhoven' },
  { meters: 180000, label: 'Amsterdam → Groningen' },
  { meters: 500000, label: 'Amsterdam → Parijs' },
]

export function roastThumb(s: Stats, rng: Rng, gymExample?: string): Roast {
  const m = s.watch!.thumbMeters
  const passed = MILESTONES.filter((x) => x.meters <= m)
  const best = passed[passed.length - 1]
  const lines = [best
    ? `Dat is verder dan **${best.label}**. Gelopen door één duim. Op de bank.`
    : 'Nog niet eens een voetbalveld. Je duim is lui. Respect, eigenlijk.']
  lines.push(gymExample
    ? `En toch zocht je **"${gymExample}"**. Je duim heeft een sixpack. De rest van je lichaam niet.`
    : pickOne(rng, ['Dit is de enige sport die je dit jaar hebt beoefend.', 'Je duim zou Olympisch kunnen. Discipline: eindeloos omhoog vegen.']))
  return {
    lines,
    note: pickOne(rng, ['duim: 10', 'sportief hoor', 'ga buiten']),
    verdict: { vak: 'Gym', grade: scaleLog(m, 300, 15000, 8.5, 1.8), remark: `duim liep ${m >= 1000 ? `${nf1(m / 1000)} km` : `${nf(m)} m`}` },
  }
}

export function roastRewatch(s: Stats, rng: Rng): Roast {
  const top = s.watch!.rewatch.top[0]
  return {
    lines: [
      `**${nf(top.count)} keer** dezelfde video. Ben je iets aan het bestuderen? Is dit je profielwerkstuk?`,
      `In totaal keek je **${nf(s.watch!.rewatch.videos)} video's** meer dan één keer. ${pickOne(rng, ['Herhaling is de moeder van de brainrot.', 'Comfortfood, maar dan voor je hersenen.'])}`,
    ],
    note: pickOne(rng, ['nog een keer?', 'obsessie', 'serieus?']),
    verdict: { vak: 'Herkansingen', grade: scaleLog(top.count, 2, 40, 8, 1.8), remark: `${nf(top.count)}x dezelfde video` },
  }
}

export function roastLikes(s: Stats, rng: Rng): Roast {
  const l = s.likes!
  const vpl = l.viewsPerLike
  const lines: string[] = []
  if (vpl) {
    lines.push(`Je liket **1 op de ${nfx(vpl)}** video's die je ziet.`)
    if (vpl < 3) lines.push('Je liket alles. Echt alles. Je hebt de normen en waarden van een golden retriever.')
    else if (vpl < 8) lines.push(pickOne(rng, ['Je bent makkelijk te pleasen. Kat valt van tafel? Like. Recept dat je nooit maakt? Like.', 'Je dubbeltikt sneller dan je denkt. Letterlijk.']))
    else if (vpl < 25) lines.push(pickOne(rng, ['Redelijk kritisch. Of gewoon te lui om twee keer te tikken.', 'Je bent zuinig met je hartjes. Net als met je complimenten in het echt.']))
    else lines.push('Je liket bijna niks. Makers werken zich een slag in de rondte en jij kijkt als een jury zonder hart.')
  } else {
    lines.push(`Dat is **${nf1(l.perDay)} likes per dag**.`)
  }
  if (l.busiestDay && l.busiestDay.count > 30) lines.push(`Op **${dateLong(l.busiestDay.date)}** gaf je **${nf(l.busiestDay.count)}** hartjes weg. Je duim was die dag aan het afreageren.`)
  return {
    lines,
    note: vpl && vpl < 8 ? pickOne(rng, ['simp', 'rustig aan', '♡♡♡']) : 'streng',
    verdict: { vak: 'Wiskunde', grade: scaleLog(l.perDay, 2, 100, 9, 1.8), remark: vpl ? `1 op de ${nfx(vpl)} geliket` : `${nf(l.count)} likes` },
  }
}

export function roastSaved(s: Stats, rng: Rng): Roast {
  const f = s.favorites!
  const lines = [pickOne(rng, ['Opgeslagen "voor later". Later is nooit gekomen.', 'Allemaal "die ga ik echt nog maken". Je hebt er nul gemaakt.'])]
  if (f.sounds) lines.push(`Plus **${nf(f.sounds)} geluiden** die je "ooit voor een video gaat gebruiken". Natuurlijk.`)
  if (f.effects) lines.push(`En **${nf(f.effects)} effecten**. Voor de content die je nooit post.`)
  return {
    lines,
    note: pickOne(rng, ['hamsteraar', 'ooit…', 'later = nooit']),
    verdict: { vak: 'Planning', grade: scaleLog(Math.max(1, f.count), 10, 1500, 8.5, 2), remark: `${nf(f.count)} keer "voor later"` },
  }
}

export function roastSearch(s: Stats, rng: Rng): Roast & { categories: ReturnType<typeof searchCategories> } {
  const se = s.searches!
  const cats = searchCategories(se)
  const lines = cats.slice(0, 2).map((c) => c.line)
  if (!lines.length) lines.push(pickOne(rng, ['Je zoekgedrag is zo random dat zelfs het algoritme het niet snapt.', 'Geen duidelijk patroon. Je bent een mysterie. Een saai mysterie.']))
  const perDay = se.count / s.days
  let grade = scaleLog(perDay, 0.2, 8, 8, 2.5)
  if (cats.some((c) => c.key === 'brainrot' || c.key === 'quit')) grade = r1(Math.max(1, grade - 1.5))
  return {
    lines,
    categories: cats,
    note: pickOne(rng, ['bronvermelding?', 'oh nee', 'hmm']),
    verdict: { vak: 'Informatica', grade, remark: `${nf(se.count)} zoekopdrachten` },
  }
}

export function roastComments(s: Stats, rng: Rng): Roast {
  const c = s.comments!
  const lines: string[] = []
  if (c.avgLen < 15) lines.push(`Gemiddeld **${nf(c.avgLen)} tekens** per reactie. Shakespeare draait zich om in zijn graf. Twee keer.`)
  else if (c.avgLen > 60) lines.push(`Gemiddeld **${nf(c.avgLen)} tekens** per reactie. Dat zijn geen reacties, dat zijn essays. Niemand heeft ze gelezen.`)
  else lines.push(`Gemiddeld **${nf(c.avgLen)} tekens**. Precies lang genoeg om niks te zeggen.`)
  const lowShare = c.lowercaseStart / c.count
  if (lowShare > 0.5) lines.push(`**${pct(lowShare)}** begint zonder hoofdletter. De juf van groep 5 huilt.`)
  if (c.caps > 2) lines.push(`**${nf(c.caps)}** keer IN HOOFDLETTERS. Waarom schreeuw je tegen een video?`)
  const lowerPenalty = lowShare * 3
  const grade = r1(clamp(8 - lowerPenalty - (c.caps / c.count) * 6 - (c.avgLen < 15 ? 1.5 : 0) - (c.oneWord / c.count) * 2, 1, 9))
  return {
    lines,
    note: pickOne(rng, ['spelling!', 'hoofdletter?', 'zin??']),
    verdict: { vak: 'Nederlands', grade, remark: `${nf(c.count)} reacties, ${nf(c.avgLen)} tekens gem.` },
  }
}

export function roastShares(s: Stats, rng: Rng): Roast {
  const sh = s.shares!
  return {
    lines: [
      `Dat is **${nf1(sh.perWeek)} per week**. ${pickOne(rng, ['Je vrienden hebben er een notificatietrauma aan overgehouden.', 'Je communiceert niet meer in woorden, alleen nog in links.'])}`,
      pickOne(rng, ['En ze antwoordden "haha" zonder te kijken. Dat weten we allebei.', 'Elke link een stille schreeuw: "zie mij, ik ben grappig".']),
    ],
    note: pickOne(rng, ['spam', 'postbode', 'genoeg!']),
    verdict: { vak: 'Communicatie', grade: scaleLog(sh.perWeek, 0.5, 40, 8.5, 2), remark: `${nf1(sh.perWeek)} links per week` },
  }
}

export function roastDms(s: Stats, rng: Rng): Roast {
  const d = s.dms!
  const share = d.mine / Math.max(1, d.total)
  const lines: string[] = []
  if (share > 0.58) lines.push(`Jij stuurt **${pct(share)}** van alle berichten. Dat heet geen gesprek. Dat heet een monoloog.`)
  else if (share < 0.42) lines.push(`Je krijgt meer berichten dan je terugstuurt (**${pct(share)}** is van jou). Gelezen om 02:14. Geen reactie. Klassiek.`)
  else lines.push(`Netjes verdeeld: **${pct(share)}** van de berichten komt van jou. Je bent saai gezond in je DM's.`)
  if (d.linksSent > 5 && d.mine > 0) lines.push(`**${pct(d.linksSent / d.mine)}** van wat jij stuurt is gewoon een TikTok-link. Praten mag ook, hoor.`)
  const grade = r1(clamp(8 - Math.abs(share - 0.5) * 10 - (d.mine ? (d.linksSent / d.mine) * 3 : 0), 1.5, 9))
  return {
    lines,
    note: pickOne(rng, ['antwoord eens', 'needy', 'gelezen ✓✓']),
    verdict: { vak: 'Sociale vaardigheden', grade, remark: `${pct(share)} van de berichten is van jou` },
  }
}

export function roastFollow(s: Stats, rng: Rng): Roast {
  const so = s.social!
  const lines: string[] = []
  const ratio = so.following / Math.max(1, so.followers)
  if (so.followers === 0) lines.push('Nul volgers. Niet eens je moeder. Dat is bijna een prestatie.')
  else if (ratio > 4) lines.push(`Economisch gezien ben je een slechte investering: je geeft **${nfx(ratio)}x** meer aandacht dan je terugkrijgt.`)
  else if (ratio > 1.3) lines.push(pickOne(rng, ['Je volgt meer mensen dan jou volgen. Fan zijn is ook een carrière.', 'Meer volgen dan gevolgd worden. Je bent het publiek, niet de show.']))
  else lines.push('Meer volgers dan je zelf volgt? Influencer-energie. Wel jammer van de rest van dit rapport.')
  if (so.spree && so.spree.count >= 5) lines.push(`Op **${dateLong(so.spree.date)}** volgde je **${nf(so.spree.count)}** accounts in één dag. Wat was er aan de hand? Een volg-aanval?`)
  return {
    lines,
    note: ratio > 4 ? pickOne(rng, ['fanclub?', 'groupie', 'oei']) : 'populair hoor',
    verdict: { vak: 'Maatschappijleer', grade: scaleLog(Math.max(ratio, 0.1), 0.8, 20, 8.5, 2), remark: `volgt ${nf(so.following)}, ${nf(so.followers)} volgers` },
  }
}

export function roastPosts(s: Stats, rng: Rng): Roast {
  const p = s.posts!
  const lines: string[] = []
  if (p.avg < 10) lines.push(pickOne(rng, ['Je publiek: je moeder, je tante, en één bot uit Kazachstan.', 'Gemiddeld minder likes dan een foto van een boterham in de familie-app.']))
  else if (p.avg < 150) lines.push('Dat is… bijna iets. Niet viraal, wel "mijn klas heeft het gezien".')
  else lines.push('Oké, influencer. Je weet dat dit een roast is, toch? Doe even normaal.')
  if (p.zero) lines.push(`**${nf(p.zero)}** ${p.zero === 1 ? 'video' : "video's"} met precies nul likes. Zelfs jij likete ${p.zero === 1 ? 'hem' : 'ze'} niet.`)
  return {
    lines,
    note: pickOne(rng, ['viraal ≠', 'kunst?', 'mwah']),
    verdict: { vak: 'CKV', grade: scaleLog(Math.max(p.avg, 0.5), 400, 1, 8.5, 2.5), remark: `${nf(p.avg)} likes gemiddeld` },
  }
}

export function roastMoney(s: Stats, rng: Rng): Roast {
  const m = s.money
  const lines: string[] = []
  if (m && m.gifts) {
    lines.push(`Je stuurde **${nf(m.gifts)} cadeautjes** naar livestreamers. ${pickOne(rng, ['Echt geld. Voor een virtuele roos. Aan iemand die je naam verkeerd uitsprak.', 'Je had ook gewoon een kaartje kunnen sturen. Gratis.'])}`)
    if (m.topReceiver) lines.push(`Grootste ontvanger: **@${m.topReceiver}**. Weten ze dat je bestaat? Nee.`)
  } else if (m && m.coinsBought) {
    lines.push('Je kocht munten. Waarvoor? Dat willen we niet eens weten.')
  }
  if (s.live) lines.push(`Je keek **${nf(s.live)} lives**. Live meekijken met vreemden die niks doen. Hobby.`)
  return {
    lines,
    note: pickOne(rng, ['€€€?!', 'zakgeld!', 'waarom']),
    verdict: { vak: 'Economie', grade: m ? scale(m.euro, 0, 60, 7, 1) : scale(s.live, 0, 200, 8, 3), remark: m ? `≈ €${nf(m.euro)} weg` : `${nf(s.live)} lives` },
  }
}

export function roastAds(s: Stats, rng: Rng): { lines: string[]; note: string } {
  const lines = [pickOne(rng, ['Je bent geen mens meer. Je bent een doelgroep.', 'Dit is hoe de advertentie-afdeling over je praat als je er niet bij bent.'])]
  if (s.ads.offTikTok.length) {
    lines.push(`En deze bedrijven vertelden TikTok wat je bij hen deed: **${s.ads.offTikTok.slice(0, 4).map((o) => o.source).join(', ')}**. Privacy is dood en jij hielp mee.`)
  }
  return { lines, note: pickOne(rng, ['eng.', 'big brother', '👁️👁️']) }
}

export function roastDevices(s: Stats, rng: Rng): Roast {
  const d = s.devices!
  const lines = [`**${nf(d.logins)} keer** ingelogd. ${d.devices.length > 1 ? `Op **${d.devices.length} apparaten**. Je hebt TikTok overal geïnstalleerd, als een virus.` : 'Altijd op hetzelfde apparaat. Trouw. Aan het verkeerde.'}`]
  if (d.mobileShare > 0.3) lines.push(`**${pct(d.mobileShare)}** via mobiele data. Je abonnement huilt elke maand een beetje.`)
  else if (d.wifiShare > 0.7) lines.push(`**${pct(d.wifiShare)}** via wifi. Je komt dus zelden buiten. Logisch.`)
  return {
    lines,
    note: pickOne(rng, ['nerd', 'oplader?', '🔋2%']),
    verdict: { vak: 'Techniek', grade: r1(clamp(7.5 - d.mobileShare * 4 - (d.devices.length - 1) * 0.8, 2, 9)), remark: `${nf(d.logins)} logins` },
  }
}

// ---------------------------------------------------------------------------
// Profiel / persona

export interface Persona { name: string; text: string; emoji: string }

export function persona(s: Stats): Persona {
  const w = s.watch
  const cands: { score: number; p: Persona }[] = []
  const add = (score: number, p: Persona) => { if (score > 0) cands.push({ score, p }) }
  if (w) {
    add(w.nightShare / 0.12, { emoji: '🦇', name: 'De 3-uur-’s-nachts-filosoof', text: 'Overdag een zombie, ’s nachts een denker. Je beste ideeën en slechtste beslissingen komen na middernacht.' })
    add((w.longestSession?.minutes ?? 0) / 180, { emoji: '🛋️', name: 'De Bingekampioen', text: 'Eén video wordt er driehonderd. De bank heeft een afdruk van je achterwerk.' })
    if (s.likes?.viewsPerLike) {
      add(4 / s.likes.viewsPerLike, { emoji: '💘', name: 'De Like-machine', text: 'Je dubbeltikt alles wat beweegt. Makers houden van je. Verder niemand.' })
      if ((s.comments?.count ?? 0) < 20) add(s.likes.viewsPerLike / 30, { emoji: '🕵️', name: 'De Stille Stalker', text: 'Kijkt alles, liket niks, zegt nooit wat. Een spook met een data-abonnement.' })
    }
    add(w.perDay / 350, { emoji: '🧟', name: 'De Doomscroll-zombie', text: 'Geen hobby’s, geen plannen, alleen de For You-pagina. Je duim beweegt ook in je slaap.' })
  }
  if (s.shares) add(s.shares.perWeek / 10, { emoji: '📮', name: 'De Doorstuurder', text: 'Je vrienden krijgen meer TikToks van jou dan van het algoritme. Ze hebben je gedempt.' })
  if (s.comments) add((s.comments.count / s.days) / 1, { emoji: '📢', name: 'Het Commentaarkanon', text: 'Geen video veilig. Je mening is gratis en dat is precies wat hij waard is.' })
  if (s.searches) add((s.searches.count / s.days) / 2, { emoji: '🔎', name: 'De Zoekmachine', text: 'Je gebruikt TikTok als Google. En je vertrouwt de antwoorden ook nog.' })
  if (s.favorites) add(s.favorites.count / 500, { emoji: '🐹', name: 'De Hamsteraar', text: 'Honderden video’s "voor later". Je digitale zolder puilt uit.' })
  if (s.posts) add(s.posts.count / 10, { emoji: '🎬', name: 'De Influencer in opleiding', text: 'Je post alsof er een publiek is. Het publiek is je moeder.' })
  cands.sort((a, b) => b.score - a.score)
  return cands[0]?.p ?? { emoji: '📱', name: 'De Gewone Doomscroller', text: 'Niet extreem, wel aanwezig. Elke dag, elk uur, een beetje.' }
}

export function finalRemark(avg: number, rng: Rng): string {
  if (avg < 4) return pickOne(rng, ['Leg je telefoon weg. Nu. Ik wacht.', 'Je ouders worden uitgenodigd voor een gesprek.'])
  if (avg < 5.5) return pickOne(rng, ['Net niet. Zoals altijd. Volgend jaar beter (nee).', 'Je zit in de gevarenzone. Het algoritme heeft gewonnen.'])
  if (avg < 7) return 'Voldoende. Maar dat komt vooral omdat de lat hier op de grond ligt.'
  return 'Een voldoende?! Je hebt vast een tweede account waar het echte drama gebeurt.'
}
