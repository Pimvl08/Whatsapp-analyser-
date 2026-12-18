import { useEffect, useRef, useState } from 'react'
import { buzz, sfx } from '../lib/sound'
import { reducedMotion } from './ui'

// ---------------------------------------------------------------------------
// Dubbel tikken = hartje. Je kunt het niet laten, dat weten we.

const HEART_QUIPS = [
  'Je liket je eigen roast. Typisch.',
  'Zelfs dit like je. Je hebt hulp nodig.',
  'Dubbel tikken is een reflex geworden, hè?',
  'Nog een hartje. Je duim werkt op de automatische piloot.',
  'Stop. Dit is geen For You-pagina.',
]

interface Heart { id: number; x: number; y: number; r: number }

export function useDoubleTapHearts(target: React.RefObject<HTMLElement>) {
  const [hearts, setHearts] = useState<Heart[]>([])
  const [toast, setToast] = useState<{ id: number; text: string } | null>(null)
  const count = useRef(0)

  useEffect(() => {
    const el = target.current
    if (!el) return
    let lastTap = 0
    let lastX = 0
    let lastY = 0
    const interactive = (t: EventTarget | null) =>
      t instanceof Element && !!t.closest('button, a, input, label, .note, .flip, .clock-wrap, .hold, .report')

    let lastSpawn = 0
    const spawn = (x: number, y: number) => {
      if (performance.now() - lastSpawn < 400) return // touch + dblclick tellen niet dubbel
      lastSpawn = performance.now()
      const id = performance.now() + Math.random()
      setHearts((h) => [...h.slice(-8), { id, x, y, r: (Math.random() - 0.5) * 40 }])
      window.setTimeout(() => setHearts((h) => h.filter((x) => x.id !== id)), 950)
      sfx.heart()
      buzz(12)
      count.current++
      if (count.current === 1 || count.current % 4 === 0) {
        setToast({ id, text: HEART_QUIPS[Math.floor(count.current / 4) % HEART_QUIPS.length] })
      }
    }
    const onUp = (e: PointerEvent) => {
      if (e.pointerType === 'mouse' || interactive(e.target)) return
      const now = performance.now()
      if (now - lastTap < 320 && Math.hypot(e.clientX - lastX, e.clientY - lastY) < 40) {
        spawn(e.clientX, e.clientY)
        lastTap = 0
      } else {
        lastTap = now
        lastX = e.clientX
        lastY = e.clientY
      }
    }
    const onDbl = (e: MouseEvent) => {
      if (interactive(e.target)) return
      window.getSelection()?.removeAllRanges()
      spawn(e.clientX, e.clientY)
    }
    el.addEventListener('pointerup', onUp)
    el.addEventListener('dblclick', onDbl)
    return () => {
      el.removeEventListener('pointerup', onUp)
      el.removeEventListener('dblclick', onDbl)
    }
  }, [target])

  const layer = (
    <>
      <div className="hearts" aria-hidden>
        {hearts.map((h) => (
          <span key={h.id} className="heart" style={{ left: h.x, top: h.y, ['--r' as string]: `${h.r}deg` }}>❤️</span>
        ))}
      </div>
      {toast && <div className="toast" key={toast.id} role="status">{toast.text}</div>}
    </>
  )
  return layer
}

// ---------------------------------------------------------------------------
// Regen van emoji's (doodshoofdjes bij onvoldoende, feest bij voldoende)

export function EmojiRain({ emojis, run }: { emojis: string[]; run: number }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    if (!run || reducedMotion()) return
    const c = ref.current
    if (!c) return
    const ctx = c.getContext('2d')
    if (!ctx) return
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    const W = window.innerWidth
    const H = window.innerHeight
    c.width = W * dpr
    c.height = H * dpr
    ctx.scale(dpr, dpr)
    const parts = Array.from({ length: 70 }, () => ({
      x: Math.random() * W,
      y: -40 - Math.random() * H * 0.8,
      vy: 2.5 + Math.random() * 4,
      vx: (Math.random() - 0.5) * 1.6,
      r: Math.random() * Math.PI,
      vr: (Math.random() - 0.5) * 0.12,
      s: 22 + Math.random() * 26,
      e: emojis[Math.floor(Math.random() * emojis.length)],
    }))
    let raf = 0
    const t0 = performance.now()
    const tick = (now: number) => {
      ctx.clearRect(0, 0, W, H)
      let alive = false
      for (const p of parts) {
        p.vy += 0.06
        p.x += p.vx
        p.y += p.vy
        p.r += p.vr
        if (p.y < H + 60) alive = true
        ctx.save()
        ctx.translate(p.x, p.y)
        ctx.rotate(p.r)
        ctx.font = `${p.s}px serif`
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(p.e, 0, 0)
        ctx.restore()
      }
      if (alive && now - t0 < 6000) raf = requestAnimationFrame(tick)
      else ctx.clearRect(0, 0, W, H)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [run, emojis])
  return <canvas ref={ref} className="rain" aria-hidden />
}
