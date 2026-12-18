import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { Stats } from '../lib/stats'
import { buildSlides, type SlideDef } from '../slides/slides'
import { SlideCtx, SlideHead } from './ui'
import { useDoubleTapHearts } from './effects'
import { setSoundEnabled, sfx, soundEnabled } from '../lib/sound'

function Slide({ def, index, total, active, seen }: { def: SlideDef; index: number; total: number; active: boolean; seen: boolean }) {
  const [revealed, setRevealed] = useState(false)
  useEffect(() => {
    if (!seen || def.gated || revealed) return
    const id = window.setTimeout(() => setRevealed(true), 280)
    return () => clearTimeout(id)
  }, [seen, def.gated, revealed])
  const reveal = useCallback(() => setRevealed(true), [])
  const ctx = useMemo(() => ({ active, seen, revealed, reveal }), [active, seen, revealed, reveal])
  return (
    <section
      className={`slide theme-${def.theme}${seen ? ' is-seen' : ''}${revealed ? ' is-revealed' : ''}${def.id === 'final' || def.id === 'comments' ? ' slide--tall' : ''}`}
      data-index={index}
      aria-label={`${def.vak}, ${index + 1} van ${total}`}
    >
      <span className="vak-bg" aria-hidden>{def.vak}</span>
      <div className="slide__inner">
        <SlideCtx.Provider value={ctx}>
          <SlideHead vak={def.vak} index={index + 1} total={total} grade={def.grade} />
          {seen ? def.render() : null}
        </SlideCtx.Provider>
      </div>
      {index === 0 && (
        <div className="scroll-hint" aria-hidden>
          <span>scroll</span>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"><path d="M6 9l6 6 6-6" /></svg>
        </div>
      )}
    </section>
  )
}

const DARK: Record<string, boolean> = { night: true, pen: true }

export function Story({ stats, onNewData }: { stats: Stats; onNewData: () => void }) {
  const scroller = useRef<HTMLDivElement>(null)
  const [current, setCurrent] = useState(0)
  const [seen, setSeen] = useState<Set<number>>(() => new Set([0]))
  const [sound, setSound] = useState(soundEnabled())
  const [privacy, setPrivacy] = useState(false)

  const goTo = useCallback((i: number) => {
    const el = scroller.current?.querySelector<HTMLElement>(`[data-index="${i}"]`)
    el?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [])

  const currentRef = useRef(0)
  currentRef.current = current

  const slides = useMemo(
    () => buildSlides(stats, {
      next: () => goTo(currentRef.current + 1),
      restart: () => goTo(0),
      newData: onNewData,
    }),
    [stats, goTo, onNewData],
  )

  // Welke slide staat in beeld?
  useEffect(() => {
    const root = scroller.current
    if (!root) return
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            const i = Number((e.target as HTMLElement).dataset.index)
            setCurrent(i)
            setSeen((s) => (s.has(i) ? s : new Set(s).add(i)))
          }
        }
      },
      // Een slide is 'actief' zodra hij de middellijn van het scherm raakt: werkt ook voor slides hoger dan het scherm
      { root, rootMargin: '-50% 0px -50% 0px', threshold: 0 },
    )
    root.querySelectorAll('[data-index]').forEach((el) => io.observe(el))
    return () => io.disconnect()
  }, [slides])

  useEffect(() => { if (current > 0) sfx.pop() }, [current])

  // Toetsenbord: pijltjes, spatie, page up/down
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement
      if (t.closest('input, textarea, [contenteditable]')) return
      if (e.key === ' ' && t.closest('button, a')) return
      if (['ArrowDown', 'PageDown', ' '].includes(e.key)) { e.preventDefault(); goTo(Math.min(slides.length - 1, currentRef.current + 1)) }
      if (['ArrowUp', 'PageUp'].includes(e.key)) { e.preventDefault(); goTo(Math.max(0, currentRef.current - 1)) }
      if (e.key === 'Home') goTo(0)
      if (e.key === 'End') goTo(slides.length - 1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [goTo, slides.length])

  const hearts = useDoubleTapHearts(scroller)
  const theme = slides[current]?.theme ?? 'paper'
  const dark = DARK[theme]

  return (
    <div className={privacy ? 'privacy-on' : ''}>
      <div
        className="chrome"
        style={{
          ['--chrome-fg' as string]: dark ? '#ffffff' : 'var(--ink)',
          ['--chrome-bg' as string]: theme === 'night' ? 'var(--night)' : theme === 'pen' ? 'var(--pen)' : theme === 'marker' ? 'var(--marker)' : 'var(--paper)',
        }}
      >
        <nav className="progress" aria-label="Voortgang">
          {slides.map((s, i) => (
            <button key={s.id} type="button" className={i <= current ? 'is-done' : ''} aria-label={`Ga naar ${s.vak}`} aria-current={i === current ? 'step' : undefined} onClick={() => goTo(i)} />
          ))}
        </nav>
        <div className="controls">
          <button
            type="button"
            className="icon-btn"
            aria-pressed={privacy}
            aria-label={privacy ? 'Namen en zoektermen weer tonen' : 'Namen en zoektermen vervagen (voor screenshots)'}
            title="Vervaag namen en zoektermen"
            onClick={() => setPrivacy((p) => !p)}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              {privacy
                ? <><path d="M3 3l18 18" /><path d="M10.6 6.1A10 10 0 0 1 12 6c6 0 9.5 6 9.5 6a17 17 0 0 1-3 3.6M6.5 7.6C3.9 9.3 2.5 12 2.5 12S6 18 12 18c1.6 0 3-.4 4.3-1" /></>
                : <><path d="M2.5 12S6 6 12 6s9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z" /><circle cx="12" cy="12" r="2.8" /></>}
            </svg>
          </button>
          <button
            type="button"
            className="icon-btn"
            aria-pressed={!sound}
            aria-label={sound ? 'Geluid uit' : 'Geluid aan'}
            title={sound ? 'Geluid uit' : 'Geluid aan'}
            onClick={() => { const v = !sound; setSound(v); setSoundEnabled(v); try { localStorage.setItem('rapport-sound', v ? '1' : '0') } catch { /* privémodus */ } }}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M4 9v6h4l5 4V5L8 9H4z" />
              {sound ? <path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12" /> : <path d="M17 9l5 6M22 9l-5 6" />}
            </svg>
          </button>
          <button type="button" className="icon-btn" aria-label="Stoppen en andere data kiezen" title="Stoppen" onClick={onNewData}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round"><path d="M6 6l12 12M18 6L6 18" /></svg>
          </button>
        </div>
      </div>

      <main className="story" ref={scroller}>
        {slides.map((def, i) => (
          <Slide key={def.id} def={def} index={i} total={slides.length} active={i === current} seen={seen.has(i)} />
        ))}
      </main>
      {hearts}
    </div>
  )
}
