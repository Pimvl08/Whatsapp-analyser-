import { createContext, Fragment, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { sfx } from '../lib/sound'
import { gradeStr, nf } from '../lib/format'

// ---------------------------------------------------------------------------
// Slide-context: elke slide weet of hij in beeld is en of hij al gezien is.

export interface SlideState {
  active: boolean
  seen: boolean
  /** Wordt true zodra de hoofd-onthulling klaar is (na gok/quiz of na een korte pauze). */
  revealed: boolean
  reveal: () => void
}

export const SlideCtx = createContext<SlideState>({ active: false, seen: false, revealed: false, reveal: () => {} })
export const useSlide = () => useContext(SlideCtx)

export const reducedMotion = () =>
  typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

// ---------------------------------------------------------------------------

/** Zet **tekst** om in markeerstift-strepen. */
export function Hl({ text }: { text: string }) {
  const parts = text.split('**')
  return (
    <>
      {parts.map((p, i) => (i % 2 ? <mark className="hl" key={i}>{p}</mark> : <Fragment key={i}>{p}</Fragment>))}
    </>
  )
}

export function Lines({ lines, delay = 0.25 }: { lines: string[]; delay?: number }) {
  return (
    <div className="lines">
      {lines.map((l, i) => (
        <p className="line" key={i} style={{ transitionDelay: `${delay + i * 0.45}s` }}>
          <Hl text={l} />
        </p>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------------------

export function CountUp({ value, start, duration = 1600, format = nf, onDone }: {
  value: number
  start: boolean
  duration?: number
  format?: (n: number) => string
  onDone?: () => void
}) {
  const [shown, setShown] = useState(0)
  const doneRef = useRef(onDone)
  doneRef.current = onDone
  useEffect(() => {
    if (!start) return
    if (reducedMotion()) {
      setShown(value)
      doneRef.current?.()
      return
    }
    let raf = 0
    let lastTick = 0
    const t0 = performance.now()
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / duration)
      const eased = 1 - Math.pow(2, -10 * p)
      setShown(value * (p >= 1 ? 1 : eased))
      if (now - lastTick > 75 && p < 0.92) { sfx.tick(); lastTick = now }
      if (p < 1) raf = requestAnimationFrame(step)
      else doneRef.current?.()
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [start, value, duration])
  return <>{format(shown)}</>
}

// ---------------------------------------------------------------------------
// Rode pen: een handgetekende, net-niet-gesloten ovaal

function wobblyEllipse(seed: number, w = 100, h = 100, pad = 2) {
  const pts: string[] = []
  const turns = 1.12
  const steps = 56
  const rx = w / 2 - pad
  const ry = h / 2 - pad
  for (let i = 0; i <= steps; i++) {
    const a = -Math.PI * 0.62 + (i / steps) * Math.PI * 2 * turns
    const wob = 1 + Math.sin(i * 0.9 + seed) * 0.025 - (i / steps) * 0.07
    const x = w / 2 + Math.cos(a) * rx * wob
    const y = h / 2 + Math.sin(a) * ry * wob * (1 - (i / steps) * 0.05)
    pts.push(`${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`)
  }
  return pts.join(' ')
}

/** Rode-pen-ovaal in echte pixels, zodat de lijn overal even dik blijft. */
export function PenCircle({ on, seed = 1 }: { on: boolean; seed?: number }) {
  const ref = useRef<SVGSVGElement>(null)
  const [size, setSize] = useState({ w: 100, h: 100 })
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const measure = () => {
      const r = el.getBoundingClientRect()
      if (r.width && r.height) setSize((s) => (Math.abs(s.w - r.width) > 1 || Math.abs(s.h - r.height) > 1 ? { w: r.width, h: r.height } : s))
    }
    measure()
    const ro = new ResizeObserver(measure)
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  const d = useMemo(() => wobblyEllipse(seed, size.w, size.h, 4), [seed, size.w, size.h])
  useEffect(() => { if (on) sfx.scribble() }, [on])
  return (
    <svg ref={ref} className={`pen-circle${on ? ' is-drawn' : ''}`} viewBox={`0 0 ${size.w} ${size.h}`} aria-hidden>
      <path d={d} pathLength={1} />
    </svg>
  )
}

export function PenNote({ text, on, style }: { text: string; on: boolean; style?: React.CSSProperties }) {
  return (
    <span className={`pen-note${on ? ' is-on' : ''}`} style={style} aria-hidden={!on}>
      {text}
    </span>
  )
}

/** Het cijfer rechtsboven op elke slide. Onvoldoendes in rood, zoals vroeger. */
export function GradeMark({ grade }: { grade: number | null }) {
  const { revealed } = useSlide()
  const [show, setShow] = useState(false)
  useEffect(() => {
    if (!revealed || grade === null) return
    const id = window.setTimeout(() => { setShow(true); sfx.scribble() }, 1400)
    return () => clearTimeout(id)
  }, [revealed, grade])
  if (grade === null) return null
  const pass = grade >= 5.5
  return (
    <div className={`grade${pass ? ' grade--pass' : ''}`} aria-label={show ? `Cijfer ${gradeStr(grade)}` : 'Cijfer volgt'}>
      {show ? (
        <>
          <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
            {pass ? <path d="M12 82 Q50 92 90 78" pathLength={1} /> : <path d={wobblyEllipse(grade)} pathLength={1} />}
          </svg>
          <span className="grade__val">{gradeStr(grade)}</span>
        </>
      ) : (
        <span className="grade__empty" aria-hidden>?</span>
      )}
    </div>
  )
}

export function SlideHead({ vak, index, total, grade }: { vak: string; index: number; total: number; grade: number | null }) {
  return (
    <div className="slide__head">
      <p className="vak">
        {vak} <small>{index} van {total}</small>
      </p>
      <GradeMark grade={grade} />
    </div>
  )
}

export function Bars({ items, max }: { items: { label: ReactNode; n: number; sensitive?: boolean; display?: string }[]; max?: number }) {
  const m = max ?? Math.max(1, ...items.map((i) => i.n))
  return (
    <ul className="bars">
      {items.map((it, i) => (
        <li key={i}>
          <span className={`bar-label${it.sensitive ? ' sensitive' : ''}`}>{it.label}</span>
          <span className="bar-n">{it.display ?? nf(it.n)}</span>
          <span className="bar-track">
            <span className="bar-fill" style={{ ['--w' as string]: String(Math.max(0.02, it.n / m)), transitionDelay: `${0.2 + i * 0.12}s` }} />
          </span>
        </li>
      ))}
    </ul>
  )
}
