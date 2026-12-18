// Kleine synth-geluidjes met WebAudio: geen audiobestanden nodig.

let ctx: AudioContext | null = null
let enabled = true

export function setSoundEnabled(on: boolean) {
  enabled = on
}
export const soundEnabled = () => enabled

function ensure(): AudioContext | null {
  if (!enabled) return null
  if (!ctx) {
    const AC = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
    if (!AC) return null
    ctx = new AC()
  }
  if (ctx.state === 'suspended') void ctx.resume()
  return ctx
}

function tone(freq: number, dur: number, type: OscillatorType, gain: number, when = 0, slideTo?: number) {
  const c = ensure()
  if (!c) return
  const t0 = c.currentTime + when
  const o = c.createOscillator()
  const g = c.createGain()
  o.type = type
  o.frequency.setValueAtTime(freq, t0)
  if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t0 + dur)
  g.gain.setValueAtTime(0.0001, t0)
  g.gain.exponentialRampToValueAtTime(gain, t0 + 0.01)
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur)
  o.connect(g).connect(c.destination)
  o.start(t0)
  o.stop(t0 + dur + 0.02)
}

export const sfx = {
  tick: () => tone(1400 + Math.random() * 300, 0.03, 'square', 0.025),
  pop: () => tone(520, 0.12, 'sine', 0.12, 0, 980),
  flip: () => tone(300, 0.09, 'triangle', 0.08, 0, 700),
  scribble: () => {
    for (let i = 0; i < 4; i++) tone(180 + Math.random() * 120, 0.05, 'sawtooth', 0.02, i * 0.05)
  },
  stamp: () => {
    tone(90, 0.25, 'sine', 0.35, 0, 40)
    tone(160, 0.08, 'square', 0.05)
  },
  win: () => [523, 659, 784, 1046].forEach((f, i) => tone(f, 0.16, 'triangle', 0.09, i * 0.08)),
  // Het klassieke "wah wah wah wahhh"
  fail: () => {
    const notes = [392, 370, 349, 330]
    notes.forEach((f, i) => tone(f, i === 3 ? 0.9 : 0.32, 'sawtooth', 0.06, i * 0.34, i === 3 ? 290 : undefined))
  },
  heart: () => tone(880, 0.08, 'sine', 0.06, 0, 1320),
}

export function buzz(pattern: number | number[]) {
  if (enabled && 'vibrate' in navigator) {
    try { navigator.vibrate(pattern) } catch { /* niet ondersteund */ }
  }
}
