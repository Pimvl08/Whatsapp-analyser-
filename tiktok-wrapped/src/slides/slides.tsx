import { useEffect, useMemo, useState, type ReactNode } from 'react'
import type { Stats } from '../lib/stats'
import { hashString, mulberry32, pickOne, shuffle, type Rng } from '../lib/rng'
import * as R from '../lib/roast'
import { WEEKDAYS, dateDM, dateLong, dateShort, distance, gradeStr, hhmm, nf, nf1, nfx } from '../lib/format'
import { buzz, sfx } from '../lib/sound'
import { Bars, CountUp, Hl, Lines, PenCircle, PenNote, useSlide } from '../components/ui'
import { DragNotes, FlipCards, GuessSlider, HoldReveal, LikeGrid, Quiz, RadialClock, RunawayButton, ThumbRoute, TugBar, WeekBars } from '../components/interactive'
import { EmojiRain } from '../components/effects'
import { drawShareCard } from '../lib/shareCard'

export type Theme = 'paper' | 'night' | 'pen' | 'marker'

export interface SlideDef {
  id: string
  theme: Theme
  vak: string
  grade: number | null
  remark?: string
  gated?: boolean
  render: () => ReactNode
}

/** Een groot getal dat optelt, met een rode cirkel en een krabbel zodra het klaar is. */
function BigNumber({ value, format, suffix, note, mid, seed = 3, noteStyle }: {
  value: number
  format?: (n: number) => string
  suffix?: string
  note?: string
  mid?: boolean
  seed?: number
  noteStyle?: React.CSSProperties
}) {
  const { revealed } = useSlide()
  const [done, setDone] = useState(false)
  return (
    <div className={`big${mid ? ' big--mid' : ''}`}>
      <CountUp value={value} start={revealed} format={format} onDone={() => { setDone(true); buzz(20) }} />
      {suffix && <small>{suffix}</small>}
      <PenCircle on={done} seed={seed} />
      {note && <PenNote text={note} on={done} style={noteStyle} />}
    </div>
  )
}

// ---------------------------------------------------------------------------

function IntroSlide({ s, onStart, intro }: { s: Stats; onStart: () => void; intro: { lines: string[]; note: string } }) {
  const { revealed } = useSlide()
  const [caught, setCaught] = useState(false)
  const name = s.profile.username ? `@${s.profile.username}` : 'Beste scroller'
  const from = s.watch?.first ?? s.period.from
  const to = s.watch?.last ?? s.period.to
  return (
    <>
      <h2 className="title" style={{ fontSize: 'clamp(2.2rem, 8vw, 3.6rem)', maxWidth: '14ch' }}>
        Je TikTok-rapport is nagekeken.
      </h2>
      <p className="line" style={{ transitionDelay: '0.2s' }}>
        <Hl text={`${name}, we hebben **${nf(s.totals.events)}** dingen die je deed doorgenomen, van ${dateShort(from)} tot ${dateShort(to)}. Het was zwaar. Voor ons. Zo meteen ook voor jou.`} />
      </p>
      {s.profile.bio && (
        <div className="bio-wrap">
          <p className="line" style={{ transitionDelay: '0.6s', fontSize: '1rem', marginBottom: 14 }}>{intro.lines[0]}</p>
          <div className="card bio-card sensitive">{s.profile.bio}</div>
          <PenNote text={intro.note} on={revealed} />
        </div>
      )}
      <div className="runaway-zone" style={{ marginTop: 12 }}>
        <button type="button" className="btn btn--pen" onClick={() => { sfx.pop(); onStart() }}>Ja, roast me</button>
        <RunawayButton onCaught={() => { setCaught(true); sfx.fail(); window.setTimeout(onStart, 900) }} />
      </div>
      {caught && <p className="pen-ink" style={{ fontSize: '1.4rem', margin: 0 }}>Haha. Nee. Je gaat toch.</p>}
      <p className="small-print">Tip: dubbel-tik ergens op het scherm. Je kunt het toch niet laten.</p>
    </>
  )
}

function CountSlide({ s, roast, seed }: { s: Stats; roast: R.Roast; seed: number }) {
  const { revealed, reveal } = useSlide()
  const w = s.watch!
  const [guessLine, setGuessLine] = useState<string | null>(null)
  if (!revealed) {
    return (
      <>
        <GuessSlider
          actual={w.count}
          question="Eerst even eerlijk zijn. Hoeveel video's denk je dat je hebt gekeken?"
          unit="video's"
          onGuess={(g) => { setGuessLine(R.guessRoast(g, w.count, mulberry32(seed))); reveal() }}
        />
        <button type="button" className="link-btn" onClick={() => { setGuessLine('Je durfde niet eens te gokken. **Lafaard.**'); reveal() }}>
          Sla over, ik wil niet gokken
        </button>
      </>
    )
  }
  return (
    <>
      <BigNumber value={w.count} note={roast.note} />
      <p className="big-label">video's bekeken</p>
      <Lines lines={[guessLine ?? '', ...roast.lines].filter(Boolean)} delay={1.2} />
      <p className="small-print">Van {dateShort(w.first)} tot {dateShort(w.last)}, volgens je kijkgeschiedenis.</p>
    </>
  )
}

function TimeSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const w = s.watch!
  const hours = w.minutes / 60
  const comps = R.timeComparisons(w.minutes)
  return (
    <>
      <BigNumber value={hours} suffix="uur" note={roast.note} seed={7} />
      <p className="big-label">{hours >= 48 ? `Dat zijn ${nf1(hours / 24)} volle dagen. Wakker. Op je telefoon.` : 'van je leven, weggeveegd.'}</p>
      <div className="compare-grid">
        {comps.map((c, i) => (
          <div className="compare" key={c.label} style={{ ['--rot' as string]: `${(i % 2 ? 1 : -1) * (1 + i * 0.4)}deg`, transitionDelay: `${0.9 + i * 0.15}s` }}>
            <b>{c.emoji} {c.value}</b>
            <span>{c.label}</span>
          </div>
        ))}
      </div>
      <Lines lines={roast.lines} delay={1.6} />
      <p className="small-print">Schatting: de tijd tussen twee video's in je kijkgeschiedenis, maximaal 3 minuten per video.</p>
    </>
  )
}

function ClockSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const w = s.watch!
  return (
    <>
      <h2 className="title">Hoe laat het misgaat</h2>
      <RadialClock hours={w.hours} peak={w.peakHour} />
      <Lines lines={roast.lines} delay={1} />
      <p className="small-print">Tik op een uur om te zien hoe erg het daar was.</p>
    </>
  )
}

function NightSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const w = s.watch!
  return (
    <>
      <BigNumber value={w.nightCount} note={roast.note} seed={11} />
      <p className="big-label">video's tussen middernacht en 5 uur 's nachts</p>
      <Lines lines={roast.lines} delay={1.2} />
    </>
  )
}

const FLIP_NOTES = ['waarom?', 'diep', 'oké…', 'ga slapen', 'hmm', 'gaat het?']

function NightSearchSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const items = useMemo(() => {
    const night = s.searches!.night
    // Liefst verschillende zoektermen, de latere tijden het eerst
    const seen = new Set<string>()
    const uniq = night.filter((x) => { const k = x.term.toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true })
    return uniq.sort((a, b) => (new Date(b.t).getHours() * 60 + new Date(b.t).getMinutes()) - (new Date(a.t).getHours() * 60 + new Date(a.t).getMinutes())).slice(0, 6)
  }, [s])
  return (
    <>
      <h2 className="title">Wat je zocht terwijl iedereen sliep</h2>
      <FlipCards
        items={items.map((x, k) => ({
          front: (<><b>{hhmm(x.t)}</b><small>{dateDM(x.t)} · tik om te zien</small></>),
          back: (<><span className="sensitive">“{x.term}”</span><small>{FLIP_NOTES[k % FLIP_NOTES.length]}</small></>),
        }))}
      />
      <Lines lines={roast.lines} delay={0.6} />
    </>
  )
}

function BingeSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const w = s.watch!
  const bd = w.busiestDay!
  return (
    <>
      <h2 className="title">De zwartste dag uit je geschiedenis</h2>
      <BigNumber value={bd.count} suffix="video's" note={roast.note} seed={5} mid />
      <p className="big-label">op {dateLong(bd.date)}</p>
      <Lines lines={roast.lines} delay={1.2} />
      <div>
        <p className="small-print" style={{ marginBottom: 8 }}>Favoriete dag om te verdwijnen: <b>{WEEKDAYS[w.weekdays.indexOf(Math.max(...w.weekdays))]}</b></p>
        <WeekBars days={w.weekdays} />
      </div>
    </>
  )
}

function RewatchSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const { revealed, reveal } = useSlide()
  const top = s.watch!.rewatch.top[0]
  return (
    <>
      <h2 className="title">Er is één video die je niet los kon laten.</h2>
      {!revealed ? (
        <HoldReveal label="Houd ingedrukt om hem te onthullen" onDone={reveal} />
      ) : (
        <div className="reveal-box" style={{ display: 'grid', gap: 16 }}>
          <BigNumber value={top.count} suffix="keer" note={roast.note} seed={13} />
          <a className="btn btn--marker" href={top.link} target="_blank" rel="noopener noreferrer" style={{ justifySelf: 'start' }}>
            Kijk ’m voor de {nf(top.count + 1)}e keer
          </a>
          <Lines lines={roast.lines} delay={1.2} />
        </div>
      )}
    </>
  )
}

function ThumbSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const m = s.watch!.thumbMeters
  const d = distance(m)
  return (
    <>
      <BigNumber value={m >= 1000 ? m / 1000 : m} format={m >= 1000 && m < 10000 ? nf1 : nf} suffix={d.unit} note={roast.note} seed={17} />
      <p className="big-label">heeft je duim omhoog geveegd</p>
      <ThumbRoute meters={m} />
      <Lines lines={roast.lines} delay={1.8} />
      <p className="small-print">Uitgaande van 8 cm duimwerk per video.</p>
    </>
  )
}

function LikesSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const l = s.likes!
  const per100 = l.viewsPerLike ? Math.max(1, Math.min(100, Math.round(100 / l.viewsPerLike))) : null
  return (
    <>
      <BigNumber value={l.count} note={roast.note} seed={19} />
      <p className="big-label">video's geliket</p>
      {per100 !== null && (
        <div style={{ display: 'grid', gap: 8 }}>
          <LikeGrid filled={per100} />
          <p className="small-print">Van elke 100 video's die je ziet, krijgen er {per100} een hartje.</p>
        </div>
      )}
      <Lines lines={roast.lines} delay={1.4} />
    </>
  )
}

function SavedSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const f = s.favorites!
  return (
    <>
      <BigNumber value={f.count} note={roast.note} seed={23} />
      <p className="big-label">video's opgeslagen "voor later"</p>
      <Lines lines={roast.lines} delay={1.2} />
    </>
  )
}

const DECOYS = ['hoe word ik rijk', 'skibidi toilet', 'gras aanraken tutorial', 'hoe stop ik met scrollen', 'kattenvideo’s', 'hoe maak ik vrienden']

function SearchSlide({ s, roast, rng }: { s: Stats; roast: ReturnType<typeof R.roastSearch>; rng: Rng }) {
  const { revealed, reveal } = useSlide()
  const se = s.searches!
  const top = se.top[0]
  const [verdict, setVerdict] = useState<string | null>(null)
  const quiz = useMemo(() => {
    const others = se.top.slice(1).map((x) => x.term)
    const pool = shuffle(rng, others.slice(0, 8)).slice(0, 3)
    for (const d of DECOYS) if (pool.length < 3 && d !== top.term && !pool.includes(d)) pool.push(d)
    const options = shuffle(rng, [top.term, ...pool])
    return { options, correct: options.indexOf(top.term) }
  }, [se, rng, top.term])

  return (
    <>
      {!revealed ? (
        <Quiz
          question="Quizvraag. Wat heb je het vaakst gezocht?"
          options={quiz.options}
          correct={quiz.correct}
          onAnswer={(ok) => {
            setVerdict(ok ? 'Goed. Je kent je eigen zwakke plek.' : 'Fout. Je weet niet eens meer wat je zoekt. Dat zegt genoeg.')
            window.setTimeout(reveal, 1100)
          }}
        />
      ) : (
        <>
          {verdict && <p className="pen-ink" style={{ fontSize: '1.5rem', margin: 0, lineHeight: 1.1 }}>{verdict}</p>}
          <h2 className="title sensitive">“{top.term}”</h2>
          <p className="big-label">{nf(top.count)} keer gezocht. Van de {nf(se.count)} zoekopdrachten in totaal.</p>
          <Bars items={se.top.slice(0, 6).map((t) => ({ label: t.term, n: t.count, sensitive: true }))} />
          <Lines lines={roast.lines} delay={1.1} />
        </>
      )}
    </>
  )
}

const NOTE_MARKS = ['spelling!', '??', 'hoofdletter', 'zin?', 'nee.', 'waarom', '1/10', 'hmm']

function CommentsSlide({ s, roast, rng }: { s: Stats; roast: R.Roast; rng: Rng }) {
  const c = s.comments!
  const notes = c.samples.slice(0, typeof window !== 'undefined' && window.innerWidth < 500 ? 6 : 8)
  const marks = useMemo(() => notes.map((_, i) => (i % 2 === 0 ? pickOne(rng, NOTE_MARKS) : '')), [notes, rng])
  return (
    <>
      <h2 className="title"><Hl text={`Je schreef **${nf(c.count)}** reacties. Hier zijn er een paar.`} /></h2>
      <DragNotes notes={notes} marks={marks} />
      <div className="stat-chips">
        {c.emojiTop[0] && <span className="stat-chip"><b>{c.emojiTop[0].e} {nf(c.emojiTop[0].count)}x</b> je favoriete emoji</span>}
        {c.laugh > 0 && <span className="stat-chip"><b>{nf(c.laugh)}x</b> "gelachen"</span>}
        {c.caps > 0 && <span className="stat-chip"><b>{nf(c.caps)}x</b> HOOFDLETTERS</span>}
      </div>
      <Lines lines={roast.lines.slice(0, window.innerHeight < 900 ? 1 : 2)} delay={0.9} />
      <p className="small-print">Sleep de briefjes gerust weg. Het internet vergeet niks.</p>
    </>
  )
}

function SharesSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const sh = s.shares!
  return (
    <>
      <BigNumber value={sh.count} note={roast.note} seed={29} />
      <p className="big-label">video's doorgestuurd</p>
      <Bars items={sh.methods.map((m) => ({ label: m.label, n: m.count }))} />
      <Lines lines={roast.lines} delay={1.3} />
    </>
  )
}

function DmSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const d = s.dms!
  return (
    <>
      <BigNumber value={d.total} note={roast.note} seed={31} mid />
      <p className="big-label">DM's in {nf(d.chats)} {d.chats === 1 ? 'gesprek' : 'gesprekken'}</p>
      <TugBar mine={d.mine} theirs={d.theirs} />
      <Bars items={d.topChats.slice(0, 4).map((c) => ({ label: c.chat, n: c.count, sensitive: true }))} />
      <Lines lines={roast.lines} delay={1.3} />
    </>
  )
}

function FollowSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const so = s.social!
  const { revealed } = useSlide()
  return (
    <>
      <h2 className="title">Vraag en aanbod</h2>
      <div className="versus">
        <div><b><CountUp value={so.following} start={revealed} /></b><span>jij volgt</span></div>
        <span className="vs">vs</span>
        <div><b><CountUp value={so.followers} start={revealed} duration={2200} /></b><span>volgen jou</span></div>
      </div>
      <Lines lines={roast.lines} delay={1.6} />
    </>
  )
}

function PostsSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const p = s.posts!
  return (
    <>
      <BigNumber value={p.count} suffix={p.count === 1 ? 'video' : "video's"} note={roast.note} seed={37} />
      <p className="big-label">zelf gepost, met gemiddeld {nfx(p.avg)} likes</p>
      {p.best.likes > 0 && (
        <p className="line" style={{ transitionDelay: '1s' }}>
          <Hl text={`Je beste werk: **${nf(p.best.likes)} likes** op ${dateShort(p.best.t)}.`} />{' '}
          {p.best.link && <a href={p.best.link} target="_blank" rel="noopener noreferrer">Bekijk hem</a>}
        </p>
      )}
      <Lines lines={roast.lines} delay={1.4} />
    </>
  )
}

function MoneySlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const m = s.money
  return (
    <>
      {m && m.euro > 0 ? (
        <>
          <BigNumber value={m.euro} format={(n) => `€${nf(n)}`} note={roast.note} seed={41} />
          <p className="big-label">verbrast aan TikTok-munten (≈ {nf(Math.max(m.coinsSent, m.coinsBought))} munten)</p>
        </>
      ) : (
        <>
          <BigNumber value={s.live} note={roast.note} seed={41} />
          <p className="big-label">livestreams bekeken</p>
        </>
      )}
      <Lines lines={roast.lines} delay={1.3} />
      {m && <p className="small-print">Omgerekend met ongeveer €0,011 per munt. Je echte bankafschrift is waarschijnlijk erger.</p>}
    </>
  )
}

function AdsSlide({ s, lines }: { s: Stats; lines: { lines: string[]; note: string } }) {
  const rng = useMemo(() => mulberry32(s.ads.interests.length + 3), [s])
  return (
    <>
      <h2 className="title">Zo ziet de advertentie-afdeling jou</h2>
      <div className="interests">
        {s.ads.interests.slice(0, 14).map((i, k) => (
          <span key={i} style={{ ['--r' as string]: `${(rng() - 0.5) * 8}deg`, transitionDelay: `${0.2 + k * 0.08}s` }}>{i}</span>
        ))}
      </div>
      <Lines lines={lines.lines} delay={1.2} />
    </>
  )
}

function DevicesSlide({ s, roast }: { s: Stats; roast: R.Roast }) {
  const d = s.devices!
  return (
    <>
      <BigNumber value={d.logins} note={roast.note} seed={43} />
      <p className="big-label">keer ingelogd</p>
      {d.devices.length > 0 && <Bars items={d.devices.map((x) => ({ label: x.name, n: x.count }))} />}
      <Lines lines={roast.lines} delay={1.3} />
    </>
  )
}

// ---------------------------------------------------------------------------

function FinalSlide({ s, verdicts, onRestart, onNewData, rng }: {
  s: Stats
  verdicts: R.Verdict[]
  onRestart: () => void
  onNewData: () => void
  rng: Rng
}) {
  const { revealed } = useSlide()
  const graded = verdicts.filter((v) => v.grade !== null) as (R.Verdict & { grade: number })[]
  const avg = graded.length ? Math.round((graded.reduce((a, b) => a + b.grade, 0) / graded.length) * 10) / 10 : 5
  const pass = avg >= 5.5
  const persona = useMemo(() => R.persona(s), [s])
  const remark = useMemo(() => R.finalRemark(avg, rng), [avg, rng])
  const [stamp, setStamp] = useState(false)
  const [rain, setRain] = useState(0)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  useEffect(() => {
    if (!revealed) return
    const t1 = window.setTimeout(() => {
      setStamp(true)
      sfx.stamp()
      buzz([80, 40, 120])
      window.setTimeout(() => { if (pass) sfx.win(); else sfx.fail(); setRain((r) => r + 1) }, 350)
    }, 300 + graded.length * 90 + 700)
    return () => clearTimeout(t1)
  }, [revealed, pass, graded.length])

  const highlights = [
    s.watch && { value: nf(s.watch.count), label: "video's" },
    s.watch && { value: `${nf(s.watch.minutes / 60)} u`, label: 'kijktijd' },
    s.watch && { value: `${String(s.watch.peakHour).padStart(2, '0')}:00`, label: 'piekuur' },
    !s.watch && s.likes && { value: nf(s.likes.count), label: 'likes' },
  ].filter(Boolean) as { value: string; label: string }[]

  const makeCard = async (share: boolean) => {
    setBusy(true)
    setMsg(null)
    try {
      const blob = await drawShareCard({ username: s.profile.username, periodLabel: s.period.key === 'all' ? `${dateShort(s.watch?.first ?? s.period.from)} – ${dateShort(s.watch?.last ?? s.period.to)}` : s.period.label, verdicts: graded, average: avg, persona, highlights })
      const file = new File([blob], 'mijn-tiktok-rapport.png', { type: 'image/png' })
      const nav = navigator as Navigator & { canShare?: (d: ShareData) => boolean }
      if (share && nav.canShare?.({ files: [file] })) {
        await navigator.share({ files: [file], title: 'Mijn TikTok-rapport', text: `Eindcijfer: ${gradeStr(avg)}. ${pass ? 'Net bevorderd.' : 'Niet bevorderd.'}` })
      } else {
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = 'mijn-tiktok-rapport.png'
        document.body.appendChild(a)
        a.click()
        a.remove()
        window.setTimeout(() => URL.revokeObjectURL(url), 4000)
        setMsg('Opgeslagen. Zet hem in je story, als je durft.')
      }
    } catch (e) {
      if (!(e instanceof DOMException && e.name === 'AbortError')) setMsg('Het plaatje maken lukte niet. Probeer het nog een keer.')
    } finally {
      setBusy(false)
    }
  }

  const canShareFiles = typeof navigator !== 'undefined' && 'canShare' in navigator

  return (
    <>
      <div className="report" aria-label="Je eindrapport">
        <div className="report__head">
          <div>
            <h3>Rapport</h3>
            <p>{s.period.key === 'all' ? 'Alle data' : `Schooljaar ${s.period.label}`}</p>
          </div>
          <div className="report__name sensitive">{s.profile.username ? `@${s.profile.username}` : 'naamloos'}</div>
        </div>
        <table>
          <tbody>
            {graded.map((v, i) => (
              <tr key={v.vak} style={{ transitionDelay: `${0.3 + i * 0.09}s` }}>
                <td className="vakname">{v.vak}</td>
                <td className={`cijfer${v.grade >= 5.5 ? ' pass' : ''}`}>{gradeStr(v.grade)}</td>
                <td className="opm">{v.remark}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="report__total">
          <span>Eindcijfer</span>
          <span className={`report__avg${pass ? ' pass' : ''}`}>
            {gradeStr(avg)}
            <PenCircle on={stamp} seed={avg} />
          </span>
        </div>
        <div className={`stamp${pass ? ' stamp--pass' : ''}${stamp ? ' is-on' : ''}`} aria-hidden={!stamp}>
          {pass ? 'BEVORDERD (net)' : 'NIET BEVORDERD'}
        </div>
      </div>
      <p className="pen-ink" style={{ fontSize: '1.45rem', margin: 0, lineHeight: 1.15 }}>Opmerking docent: {remark}</p>
      <div className="persona">
        <span className="persona__emoji" aria-hidden>{persona.emoji}</span>
        <div>
          <h3>Je profiel: {persona.name}</h3>
          <p>{persona.text}</p>
        </div>
      </div>
      <div className="final-actions">
        <button type="button" className="btn btn--pen" disabled={busy} onClick={() => makeCard(canShareFiles)}>
          {canShareFiles ? 'Deel je rapport' : 'Download je rapport'}
        </button>
        {canShareFiles && <button type="button" className="btn btn--ghost" disabled={busy} onClick={() => makeCard(false)}>Opslaan als plaatje</button>}
      </div>
      {msg && <p className="small-print" role="status">{msg}</p>}
      <div className="final-actions">
        <button type="button" className="link-btn" onClick={onRestart}>Nog een keer vanaf het begin</button>
        <button type="button" className="link-btn" onClick={onNewData}>Andere data uploaden</button>
      </div>
      <EmojiRain run={rain} emojis={pass ? ['🎉', '⭐', '🏆', '✨'] : ['💀', '📉', '🪦', '😭', '🧠']} />
    </>
  )
}

// ---------------------------------------------------------------------------

export function buildSlides(s: Stats, actions: { next: () => void; restart: () => void; newData: () => void }): SlideDef[] {
  const seed = hashString((s.profile.username ?? 'anon') + s.period.key)
  const rng = mulberry32(seed)
  const defs: SlideDef[] = []
  const w = s.watch

  const intro = R.roastIntro(s, rng)
  defs.push({ id: 'intro', theme: 'paper', vak: 'Mentoruur', grade: null, render: () => <IntroSlide s={s} intro={intro} onStart={actions.next} /> })

  if (w) {
    const count = R.roastCount(s, rng)
    defs.push({ id: 'count', theme: 'night', vak: count.verdict.vak, grade: count.verdict.grade, remark: count.verdict.remark, gated: true, render: () => <CountSlide s={s} roast={count} seed={seed + 1} /> })
    const time = R.roastTime(s, rng)
    defs.push({ id: 'time', theme: 'pen', vak: time.verdict.vak, grade: time.verdict.grade, remark: time.verdict.remark, render: () => <TimeSlide s={s} roast={time} /> })
    const clock = R.roastClock(s, rng)
    defs.push({ id: 'clock', theme: 'paper', vak: clock.verdict.vak, grade: clock.verdict.grade, remark: clock.verdict.remark, render: () => <ClockSlide s={s} roast={clock} /> })
    if (w.nightCount > 0) {
      const night = R.roastNight(s, rng)
      defs.push({ id: 'night', theme: 'night', vak: night.verdict.vak, grade: night.verdict.grade, remark: night.verdict.remark, render: () => <NightSlide s={s} roast={night} /> })
    }
  }
  if (s.searches && s.searches.night.length >= 2) {
    const ns = R.roastNightSearch(s, rng)
    defs.push({ id: 'nightsearch', theme: 'night', vak: ns.verdict.vak, grade: ns.verdict.grade, remark: ns.verdict.remark, render: () => <NightSearchSlide s={s} roast={ns} /> })
  }
  if (w && w.busiestDay) {
    const binge = R.roastBinge(s, rng)
    defs.push({ id: 'binge', theme: 'marker', vak: binge.verdict.vak, grade: binge.verdict.grade, remark: binge.verdict.remark, render: () => <BingeSlide s={s} roast={binge} /> })
  }
  if (w && w.rewatch.top[0] && w.rewatch.top[0].count >= 3) {
    const rw = R.roastRewatch(s, rng)
    defs.push({ id: 'rewatch', theme: 'paper', vak: rw.verdict.vak, grade: rw.verdict.grade, remark: rw.verdict.remark, gated: true, render: () => <RewatchSlide s={s} roast={rw} /> })
  }
  if (w && w.thumbMeters >= 20) {
    const gym = s.searches ? R.searchCategories(s.searches).find((c) => c.key === 'gym')?.example : undefined
    const th = R.roastThumb(s, rng, gym)
    defs.push({ id: 'thumb', theme: 'night', vak: th.verdict.vak, grade: th.verdict.grade, remark: th.verdict.remark, render: () => <ThumbSlide s={s} roast={th} /> })
  }
  if (s.likes) {
    const lk = R.roastLikes(s, rng)
    defs.push({ id: 'likes', theme: 'pen', vak: lk.verdict.vak, grade: lk.verdict.grade, remark: lk.verdict.remark, render: () => <LikesSlide s={s} roast={lk} /> })
  }
  if (s.favorites && s.favorites.count > 0) {
    const sv = R.roastSaved(s, rng)
    defs.push({ id: 'saved', theme: 'paper', vak: sv.verdict.vak, grade: sv.verdict.grade, remark: sv.verdict.remark, render: () => <SavedSlide s={s} roast={sv} /> })
  }
  if (s.searches && s.searches.top.length >= 1) {
    const sr = R.roastSearch(s, rng)
    const srRng = mulberry32(seed + 7)
    defs.push({ id: 'search', theme: 'marker', vak: sr.verdict.vak, grade: sr.verdict.grade, remark: sr.verdict.remark, gated: true, render: () => <SearchSlide s={s} roast={sr} rng={srRng} /> })
  }
  if (s.comments && s.comments.samples.length) {
    const cm = R.roastComments(s, rng)
    const cmRng = mulberry32(seed + 11)
    defs.push({ id: 'comments', theme: 'paper', vak: cm.verdict.vak, grade: cm.verdict.grade, remark: cm.verdict.remark, render: () => <CommentsSlide s={s} roast={cm} rng={cmRng} /> })
  }
  if (s.shares) {
    const sh = R.roastShares(s, rng)
    defs.push({ id: 'shares', theme: 'night', vak: sh.verdict.vak, grade: sh.verdict.grade, remark: sh.verdict.remark, render: () => <SharesSlide s={s} roast={sh} /> })
  }
  if (s.dms && s.dms.total >= 5) {
    const dm = R.roastDms(s, rng)
    defs.push({ id: 'dms', theme: 'paper', vak: dm.verdict.vak, grade: dm.verdict.grade, remark: dm.verdict.remark, render: () => <DmSlide s={s} roast={dm} /> })
  }
  if (s.social) {
    const fo = R.roastFollow(s, rng)
    defs.push({ id: 'follow', theme: 'marker', vak: fo.verdict.vak, grade: fo.verdict.grade, remark: fo.verdict.remark, render: () => <FollowSlide s={s} roast={fo} /> })
  }
  if (s.posts) {
    const po = R.roastPosts(s, rng)
    defs.push({ id: 'posts', theme: 'night', vak: po.verdict.vak, grade: po.verdict.grade, remark: po.verdict.remark, render: () => <PostsSlide s={s} roast={po} /> })
  }
  if ((s.money && (s.money.gifts || s.money.coinsBought)) || s.live > 0) {
    const mo = R.roastMoney(s, rng)
    defs.push({ id: 'money', theme: 'pen', vak: mo.verdict.vak, grade: mo.verdict.grade, remark: mo.verdict.remark, render: () => <MoneySlide s={s} roast={mo} /> })
  }
  if (s.ads.interests.length >= 2) {
    const ad = R.roastAds(s, rng)
    defs.push({ id: 'ads', theme: 'night', vak: 'Psychologie', grade: null, render: () => <AdsSlide s={s} lines={ad} /> })
  }
  if (s.devices) {
    const dv = R.roastDevices(s, rng)
    defs.push({ id: 'devices', theme: 'paper', vak: dv.verdict.vak, grade: dv.verdict.grade, remark: dv.verdict.remark, render: () => <DevicesSlide s={s} roast={dv} /> })
  }

  const verdicts: R.Verdict[] = defs.filter((d) => d.grade !== null).map((d) => ({ vak: d.vak, grade: d.grade, remark: d.remark ?? '' }))
  const finalRng = mulberry32(seed + 99)
  defs.push({ id: 'final', theme: 'paper', vak: 'Eindrapport', grade: null, render: () => <FinalSlide s={s} verdicts={verdicts} onRestart={actions.restart} onNewData={actions.newData} rng={finalRng} /> })
  return defs
}

