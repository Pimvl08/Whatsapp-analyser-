import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { buzz, sfx } from '../lib/sound'
import { hourLabel, nf, WEEKDAYS } from '../lib/format'
import { mulberry32 } from '../lib/rng'
import { MILESTONES } from '../lib/roast'
import { useSlide } from './ui'

// ---------------------------------------------------------------------------
// De "Nee"-knop die wegvlucht

const RUN_LABELS = ['Nee, ik ben bang', 'Echt niet', 'Laat me gaan', 'Mama?', 'Oké, nee', 'Er is geen ontkomen aan']

export function RunawayButton({ onCaught }: { onCaught: () => void }) {
  const [tries, setTries] = useState(0)
  const [pos, setPos] = useState({ x: 0, y: 0 })
  const flee = () => {
    if (tries >= RUN_LABELS.length - 1) return
    const ang = Math.random() * Math.PI * 2
    const dist = 70 + Math.random() * 70
    const maxX = Math.min(140, window.innerWidth / 2 - 90)
    setPos({ x: Math.max(-maxX, Math.min(maxX, Math.cos(ang) * dist)), y: Math.max(-90, Math.min(90, Math.sin(ang) * dist)) })
    setTries((t) => t + 1)
    sfx.flip()
    buzz(15)
  }
  const done = tries >= RUN_LABELS.length - 1
  return (
    <button
      type="button"
      className="btn btn--ghost runaway"
      style={{ transform: `translate(${pos.x}px, ${pos.y}px)` }}
      onPointerEnter={(e) => { if (e.pointerType === 'mouse') flee() }}
      onPointerDown={(e) => { if (e.pointerType !== 'mouse' && !done) { e.preventDefault(); flee() } }}
      onClick={() => { if (done) onCaught(); else if (tries === 0) flee(); else onCaught() }}
    >
      {RUN_LABELS[tries]}
    </button>
  )
}

// ---------------------------------------------------------------------------
// Gok-slider (logaritmisch, want mensen hebben geen idee van orde van grootte)

function niceRound(n: number) {
  if (n < 100) return Math.round(n)
  const mag = Math.pow(10, Math.floor(Math.log10(n)) - 1)
  return Math.round(n / mag) * mag
}

export function GuessSlider({ actual, question, unit, onGuess }: { actual: number; question: string; unit: string; onGuess: (g: number) => void }) {
  const min = Math.max(10, Math.min(100, actual / 20))
  const max = Math.max(1000, actual * 5)
  const [pos, setPos] = useState(380)
  const [locked, setLocked] = useState(false)
  const value = niceRound(min * Math.pow(max / min, pos / 1000))
  const last = useRef(value)
  useEffect(() => {
    if (value !== last.current) { sfx.tick(); last.current = value }
  }, [value])
  return (
    <div className="guess">
      <p className="guess__q">{question}</p>
      <div className="guess__val" aria-live="polite">{nf(value)} <small style={{ fontSize: '0.35em', fontWeight: 700 }}>{unit}</small></div>
      <input
        className="range"
        type="range"
        min={0}
        max={1000}
        value={pos}
        disabled={locked}
        aria-label={question}
        aria-valuetext={`${nf(value)} ${unit}`}
        style={{ ['--p' as string]: `${pos / 10}%` }}
        onChange={(e) => setPos(+e.target.value)}
      />
      <div className="guess__row">
        <button type="button" className="btn btn--pen" disabled={locked} onClick={() => { setLocked(true); onGuess(value) }}>
          Dit is mijn gok
        </button>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------

export function Quiz({ question, options, correct, onAnswer }: { question: string; options: string[]; correct: number; onAnswer: (ok: boolean) => void }) {
  const [picked, setPicked] = useState<number | null>(null)
  return (
    <div className="quiz" role="group" aria-label={question}>
      <p className="quiz__q">{question}</p>
      {options.map((o, i) => {
        const cls = picked === null ? '' : i === correct ? 'is-right' : i === picked ? 'is-wrong' : 'is-dim'
        return (
          <button
            key={i}
            type="button"
            className={`opt ${cls}`}
            disabled={picked !== null}
            onClick={() => {
              setPicked(i)
              const ok = i === correct
              if (ok) { sfx.win(); buzz(30) } else { sfx.fail(); buzz([40, 60, 40]) }
              onAnswer(ok)
            }}
          >
            <span>{o}</span>
            {picked !== null && i === correct && <span className="quiz__mark">✓ deze</span>}
            {picked === i && i !== correct && <span className="quiz__mark">✗</span>}
          </button>
        )
      })}
    </div>
  )
}

// ---------------------------------------------------------------------------

export function FlipCards({ items }: { items: { front: ReactNode; back: ReactNode }[] }) {
  const [flipped, setFlipped] = useState<Set<number>>(new Set())
  return (
    <div className="flips">
      {items.map((it, i) => (
        <button
          key={i}
          type="button"
          className={`flip${flipped.has(i) ? ' is-flipped' : ''}`}
          aria-pressed={flipped.has(i)}
          onClick={() => {
            sfx.flip()
            setFlipped((s) => { const n = new Set(s); if (n.has(i)) n.delete(i); else n.add(i); return n })
          }}
        >
          <span className="flip__front">{it.front}</span>
          <span className="flip__back" aria-hidden={!flipped.has(i)}>{it.back}</span>
        </button>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------------------

export function HoldReveal({ label, ms = 1300, onDone }: { label: string; ms?: number; onDone: () => void }) {
  const [p, setP] = useState(0)
  const [holding, setHolding] = useState(false)
  const raf = useRef(0)
  const start = useRef(0)
  const done = useRef(false)

  const stop = () => {
    setHolding(false)
    cancelAnimationFrame(raf.current)
    if (!done.current) setP(0)
  }
  const begin = () => {
    if (done.current) return
    setHolding(true)
    start.current = performance.now()
    let lastBuzz = 0
    const step = (now: number) => {
      const v = Math.min(1, (now - start.current) / ms)
      setP(v)
      if (now - lastBuzz > 120) { sfx.tick(); buzz(8); lastBuzz = now }
      if (v >= 1) {
        done.current = true
        setHolding(false)
        sfx.pop()
        buzz(60)
        onDone()
        return
      }
      raf.current = requestAnimationFrame(step)
    }
    raf.current = requestAnimationFrame(step)
  }
  useEffect(() => () => cancelAnimationFrame(raf.current), [])

  return (
    <button
      type="button"
      className={`hold${holding ? ' is-holding' : ''}`}
      style={{ ['--h' as string]: String(p) }}
      onPointerDown={(e) => { (e.target as Element).setPointerCapture?.(e.pointerId); begin() }}
      onPointerUp={stop}
      onPointerCancel={stop}
      onPointerLeave={stop}
      onKeyDown={(e) => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); begin() } }}
      onKeyUp={stop}
      onContextMenu={(e) => e.preventDefault()}
    >
      <span className="hold__fill" aria-hidden />
      <span className="hold__ring" aria-hidden>{holding ? '😬' : '👆'}</span>
      <span>{label}</span>
    </button>
  )
}

// ---------------------------------------------------------------------------
// Sleepbare reactie-briefjes

export function DragNotes({ notes, marks }: { notes: string[]; marks: string[] }) {
  const ref = useRef<HTMLDivElement>(null)
  const [layout, setLayout] = useState<{ x: number; y: number; r: number; z: number }[]>([])
  const zTop = useRef(notes.length)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const w = el.clientWidth
    const h = el.clientHeight
    const rng = mulberry32(notes.length * 7919)
    setLayout(notes.map((_, i) => ({
      x: rng() * Math.max(0, w * 0.42),
      y: (i / Math.max(1, notes.length - 1)) * Math.max(0, h - 70) * 0.92 + (rng() - 0.5) * 18,
      r: (rng() - 0.5) * 14,
      z: i,
    })))
  }, [notes])

  const drag = useRef<{ i: number; dx: number; dy: number; id: number } | null>(null)

  return (
    <div className="notes" ref={ref}>
      {notes.map((n, i) => {
        const l = layout[i] ?? { x: 0, y: 0, r: 0, z: i }
        return (
          <div
            key={i}
            className={`note${drag.current?.i === i ? ' is-dragging' : ''}`}
            style={{ ['--x' as string]: `${l.x}px`, ['--y' as string]: `${l.y}px`, ['--r' as string]: `${l.r}deg`, zIndex: l.z, transitionDelay: drag.current ? '0s' : `${0.1 + i * 0.08}s` }}
            onPointerDown={(e) => {
              e.currentTarget.setPointerCapture(e.pointerId)
              zTop.current++
              drag.current = { i, dx: e.clientX - l.x, dy: e.clientY - l.y, id: e.pointerId }
              setLayout((ls) => ls.map((x, j) => (j === i ? { ...x, z: zTop.current, r: 0 } : x)))
              sfx.pop()
            }}
            onPointerMove={(e) => {
              const d = drag.current
              if (!d || d.i !== i) return
              const box = ref.current!.getBoundingClientRect()
              const nx = Math.max(-20, Math.min(box.width - 60, e.clientX - d.dx))
              const ny = Math.max(-20, Math.min(box.height - 30, e.clientY - d.dy))
              setLayout((ls) => ls.map((x, j) => (j === i ? { ...x, x: nx, y: ny } : x)))
            }}
            onPointerUp={() => {
              drag.current = null
              setLayout((ls) => ls.map((x, j) => (j === i ? { ...x, r: (Math.random() - 0.5) * 10 } : x)))
            }}
          >
            {n}
            {marks[i] && <span className="note__mark">{marks[i]}</span>}
          </div>
        )
      })}
    </div>
  )
}

// ---------------------------------------------------------------------------

export function LikeGrid({ filled }: { filled: number }) {
  const { revealed } = useSlide()
  const [n, setN] = useState(0)
  useEffect(() => {
    if (!revealed) return
    let i = 0
    const id = window.setInterval(() => {
      i++
      setN(i)
      if (i % 3 === 0) sfx.heart()
      if (i >= filled) clearInterval(id)
    }, Math.max(18, 900 / Math.max(1, filled)))
    return () => clearInterval(id)
  }, [revealed, filled])
  return (
    <div className="like-grid" role="img" aria-label={`${filled} van de 100 video's geliket`}>
      {Array.from({ length: 100 }, (_, i) => (
        <i key={i} className={i < n ? 'on' : ''}>{i < n ? '♥' : ''}</i>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------------------

export function ThumbRoute({ meters }: { meters: number }) {
  const { revealed } = useSlide()
  const stops = useMemo(() => {
    const passedIdx = MILESTONES.findIndex((m) => m.meters > meters)
    const nextIdx = passedIdx === -1 ? MILESTONES.length - 1 : passedIdx
    const from = Math.max(0, nextIdx - 3)
    return MILESTONES.slice(from, nextIdx + 1)
  }, [meters])
  const lo = Math.log10(stops[0].meters * 0.5)
  const hi = Math.log10(stops[stops.length - 1].meters)
  const p = Math.max(0.03, Math.min(1, (Math.log10(Math.max(meters, 1)) - lo) / (hi - lo)))
  return (
    <div className="route">
      <div className="route__track">
        <div className="route__fill" style={{ width: revealed ? `${p * 100}%` : 0 }} />
        <span className="route__thumb" style={{ left: revealed ? `${p * 100}%` : 0 }} aria-hidden>👍</span>
      </div>
      <ol className="route__stops">
        {stops.map((s) => {
          const passed = revealed && s.meters <= meters
          return (
            <li key={s.label} className={passed ? 'is-passed' : ''}>
              {s.label}
              {passed && <span className="tick">✓ gehaald</span>}
            </li>
          )
        })}
      </ol>
    </div>
  )
}

// ---------------------------------------------------------------------------

export function TugBar({ mine, theirs }: { mine: number; theirs: number }) {
  const { revealed } = useSlide()
  const total = Math.max(1, mine + theirs)
  const pm = revealed ? (mine / total) * 100 : 50
  return (
    <div className="tug">
      <div className="tug__bar">
        <div className="tug__me" style={{ flexBasis: `${Math.max(14, Math.min(86, pm))}%` }}>Jij {nf(mine)}</div>
        <div className="tug__them" style={{ flexBasis: `${Math.max(14, Math.min(86, 100 - pm))}%` }}>{nf(theirs)} zij</div>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------

export function RadialClock({ hours, peak }: { hours: number[]; peak: number }) {
  const { revealed } = useSlide()
  const [sel, setSel] = useState<number | null>(null)
  const max = Math.max(1, ...hours)
  const total = hours.reduce((a, b) => a + b, 0)
  const shown = sel ?? peak
  return (
    <div className="clock-wrap">
      <svg viewBox="-190 -190 380 380" role="img" aria-label={`Kijkgedrag per uur, piek om ${hourLabel(peak)}`}>
        <circle r="58" fill="none" stroke="currentColor" strokeOpacity="0.2" strokeWidth="1.5" />
        {hours.map((v, h) => {
          const len = 12 + (v / max) * 84
          const angle = (h / 24) * 360
          return (
            <g key={h} transform={`rotate(${angle})`}>
              <rect
                className={`clock-bar${h === peak ? ' is-peak' : ''}${sel === h ? ' is-sel' : ''}`}
                x={-7}
                y={-64 - len}
                width={14}
                height={len}
                rx={5}
                style={{
                  transform: revealed ? 'scaleY(1)' : 'scaleY(0)',
                  transition: `transform 0.7s cubic-bezier(.34,1.56,.64,1) ${0.03 * h}s`,
                }}
                onPointerEnter={(e) => { if (e.pointerType === 'mouse') setSel(h) }}
                onClick={() => { setSel(h); sfx.tick() }}
              />
            </g>
          )
        })}
        {[0, 6, 12, 18].map((h) => {
          const a = (h / 24) * Math.PI * 2 - Math.PI / 2
          return (
            <text key={h} className="clock-num" x={Math.cos(a) * 174} y={Math.sin(a) * 174 + 5} textAnchor="middle">
              {String(h).padStart(2, '0')}
            </text>
          )
        })}
      </svg>
      <div className="clock-center" aria-live="polite">
        <div>
          <b>{hourLabel(shown)}</b>
          <span>{Math.round((hours[shown] / Math.max(1, total)) * 100)}% van alles</span>
        </div>
      </div>
    </div>
  )
}

export function WeekBars({ days }: { days: number[] }) {
  const max = Math.max(1, ...days)
  const mi = days.indexOf(max)
  return (
    <div className="week" role="img" aria-label={`Drukste dag: ${WEEKDAYS[mi]}`}>
      {days.map((d, i) => (
        <div key={i} className={i === mi ? 'is-max' : ''}>
          <i style={{ height: `${Math.max(6, (d / max) * 100)}%`, transitionDelay: `${0.1 + i * 0.07}s` }} />
          <span>{WEEKDAYS[i].slice(0, 2)}</span>
        </div>
      ))}
    </div>
  )
}
