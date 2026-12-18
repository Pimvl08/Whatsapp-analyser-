// Tekent het eindrapport als staande PNG (1080×1920) om te delen in je story.

import type { Verdict, Persona } from './roast'
import { gradeStr } from './format'

export interface CardInput {
  username?: string
  periodLabel: string
  verdicts: Verdict[]
  average: number
  persona: Persona
  highlights: { value: string; label: string }[]
}

const W = 1080
const H = 1920
const INK = '#14163a'
const PEN = '#e0262b'
const PASS = '#1f47c9'

function wobble(ctx: CanvasRenderingContext2D, cx: number, cy: number, rx: number, ry: number) {
  ctx.beginPath()
  const steps = 60
  for (let i = 0; i <= steps; i++) {
    const a = -Math.PI * 0.6 + (i / steps) * Math.PI * 2 * 1.1
    const w = 1 + Math.sin(i * 0.8) * 0.02 + (i / steps) * 0.05
    const x = cx + Math.cos(a) * rx * w
    const y = cy + Math.sin(a) * ry * w
    if (i) ctx.lineTo(x, y)
    else ctx.moveTo(x, y)
  }
  ctx.stroke()
}

type Stretch = 'normal' | 'semi-condensed' | 'semi-expanded' | 'expanded'
function setStretch(ctx: CanvasRenderingContext2D, s: Stretch) {
  if ('fontStretch' in ctx) ctx.fontStretch = s
}

function fitText(ctx: CanvasRenderingContext2D, text: string, maxW: number) {
  if (ctx.measureText(text).width <= maxW) return text
  let t = text
  while (t.length > 1 && ctx.measureText(t + '…').width > maxW) t = t.slice(0, -1)
  return t + '…'
}

export async function drawShareCard(d: CardInput): Promise<Blob> {
  try {
    await Promise.all([
      document.fonts.load('900 80px Archivo'),
      document.fonts.load('700 40px Archivo'),
      document.fonts.load('60px "Gochi Hand"'),
    ])
  } catch { /* fallback-fonts zijn ook prima */ }

  const c = document.createElement('canvas')
  c.width = W
  c.height = H
  const ctx = c.getContext('2d')!

  // Ruitjespapier
  ctx.fillStyle = '#f2f5fa'
  ctx.fillRect(0, 0, W, H)
  ctx.strokeStyle = '#c9d6ea'
  ctx.lineWidth = 2
  for (let x = 0; x <= W; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke() }
  for (let y = 0; y <= H; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke() }
  ctx.strokeStyle = 'rgba(224,38,43,.55)'
  ctx.lineWidth = 4
  ctx.beginPath(); ctx.moveTo(100, 0); ctx.lineTo(100, H); ctx.stroke()

  const L = 140
  const R = W - 80

  // Kop
  ctx.fillStyle = INK
  ctx.textBaseline = 'alphabetic'
  setStretch(ctx, 'expanded')
  ctx.font = '900 104px Archivo, sans-serif'
  ctx.fillText('TikTok-', L, 190)
  ctx.fillText('rapport', L, 292)
  setStretch(ctx, 'normal')
  ctx.font = '600 34px Archivo, sans-serif'
  ctx.fillStyle = '#4a4f7a'
  ctx.fillText(fitText(ctx, `Periode: ${d.periodLabel}`, R - L), L, 352)
  ctx.font = '58px "Gochi Hand", cursive'
  ctx.fillStyle = PASS
  ctx.fillText(fitText(ctx, d.username ? `@${d.username}` : 'anonieme scroller', R - L), L, 422)

  // Vaste zones van onder naar boven, zodat niks overlapt
  const footY = H - 70
  const hiY = H - 240
  const personaY = H - 340
  const totalY = H - 640
  const tableTop = 490
  const tableBottom = totalY - 60

  // Tabel
  ctx.strokeStyle = INK
  ctx.lineWidth = 5
  ctx.beginPath(); ctx.moveTo(L, tableTop - 10); ctx.lineTo(R, tableTop - 10); ctx.stroke()
  const rows = d.verdicts.slice(0, 14)
  const rowH = Math.min(78, (tableBottom - tableTop) / Math.max(1, rows.length))
  const fs = Math.min(40, rowH * 0.55)
  let y = tableTop + rowH * 0.68
  for (const v of rows) {
    ctx.font = `700 ${fs}px Archivo, sans-serif`
    ctx.fillStyle = INK
    setStretch(ctx, 'semi-condensed')
    ctx.fillText(fitText(ctx, v.vak, 560), L, y)
    setStretch(ctx, 'normal')
    if (v.grade !== null) {
      ctx.font = `${fs * 1.6}px "Gochi Hand", cursive`
      ctx.fillStyle = v.grade >= 5.5 ? PASS : PEN
      ctx.textAlign = 'right'
      ctx.fillText(gradeStr(v.grade), R - 10, y + 4)
      ctx.textAlign = 'left'
    }
    ctx.strokeStyle = '#a9bddb'
    ctx.lineWidth = 2
    ctx.beginPath(); ctx.moveTo(L, y + rowH * 0.32); ctx.lineTo(R, y + rowH * 0.32); ctx.stroke()
    y += rowH
  }

  // Eindcijfer
  const pass = d.average >= 5.5
  ctx.fillStyle = INK
  setStretch(ctx, 'expanded')
  ctx.font = '900 54px Archivo, sans-serif'
  ctx.fillText('Eindcijfer', L, totalY + 40)
  setStretch(ctx, 'normal')
  ctx.font = '150px "Gochi Hand", cursive'
  ctx.fillStyle = pass ? PASS : PEN
  ctx.textAlign = 'right'
  ctx.fillText(gradeStr(d.average), R - 40, totalY + 75)
  ctx.textAlign = 'left'
  ctx.strokeStyle = pass ? PASS : PEN
  ctx.lineWidth = 7
  wobble(ctx, R - 140, totalY + 25, 150, 95)

  // Stempel
  ctx.save()
  ctx.translate(L + 260, totalY + 150)
  ctx.rotate(-0.16)
  ctx.strokeStyle = pass ? PASS : PEN
  ctx.fillStyle = pass ? PASS : PEN
  ctx.lineWidth = 8
  setStretch(ctx, 'expanded')
  ctx.font = '900 54px Archivo, sans-serif'
  const stamp = pass ? 'BEVORDERD (net)' : 'NIET BEVORDERD'
  const sw = ctx.measureText(stamp).width
  ctx.strokeRect(-sw / 2 - 28, -60, sw + 56, 88)
  ctx.lineWidth = 3
  ctx.strokeRect(-sw / 2 - 18, -50, sw + 36, 68)
  ctx.textAlign = 'center'
  ctx.fillText(stamp, 0, 4)
  ctx.restore()
  setStretch(ctx, 'normal')

  // Profiel
  ctx.font = '60px serif'
  ctx.fillText(d.persona.emoji, L, personaY)
  ctx.fillStyle = INK
  setStretch(ctx, 'semi-expanded')
  ctx.font = '900 46px Archivo, sans-serif'
  ctx.fillText(fitText(ctx, d.persona.name, R - L - 90), L + 86, personaY - 6)
  setStretch(ctx, 'normal')

  // Highlights
  const hl = d.highlights.slice(0, 3)
  const colW = (R - L) / Math.max(1, hl.length)
  hl.forEach((h, i) => {
    const x = L + i * colW
    ctx.fillStyle = INK
    setStretch(ctx, 'expanded')
    ctx.font = '900 60px Archivo, sans-serif'
    ctx.fillText(fitText(ctx, h.value, colW - 24), x, hiY)
    setStretch(ctx, 'normal')
    ctx.font = '600 30px Archivo, sans-serif'
    ctx.fillStyle = '#4a4f7a'
    ctx.fillText(fitText(ctx, h.label, colW - 24), x, hiY + 44)
  })

  // Voet
  ctx.strokeStyle = INK
  ctx.lineWidth = 3
  ctx.beginPath(); ctx.moveTo(L, footY - 100); ctx.lineTo(R, footY - 100); ctx.stroke()
  ctx.font = '42px "Gochi Hand", cursive'
  ctx.fillStyle = PEN
  ctx.fillText('Maak je eigen rapport (als je durft):', L, footY - 48)
  ctx.font = '700 36px Archivo, sans-serif'
  ctx.fillStyle = INK
  ctx.fillText(location.host || 'tiktok-rapport', L, footY)

  return new Promise((res, rej) => c.toBlob((b) => (b ? res(b) : rej(new Error('PNG maken mislukt'))), 'image/png'))
}
