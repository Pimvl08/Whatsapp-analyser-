const nlInt = new Intl.NumberFormat('nl-NL', { maximumFractionDigits: 0 })
const nl1 = new Intl.NumberFormat('nl-NL', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

export const nf = (n: number) => nlInt.format(Math.round(n))
export const nf1 = (n: number) => nl1.format(n)
/** Rond af op 1 decimaal maar laat ",0" weg. */
export const nfx = (n: number) => (Math.abs(n - Math.round(n)) < 0.05 ? nf(n) : nf1(n))
export const pct = (share: number) => `${nf(share * 100)}%`

export const hhmm = (t: number) => new Date(t).toLocaleTimeString('nl-NL', { hour: '2-digit', minute: '2-digit' })
export const hourLabel = (h: number) => `${String(h).padStart(2, '0')}:00`

export const dateLong = (t: number) =>
  new Date(t).toLocaleDateString('nl-NL', { weekday: 'long', day: 'numeric', month: 'long' })
export const dateShort = (t: number) =>
  new Date(t).toLocaleDateString('nl-NL', { day: 'numeric', month: 'long', year: 'numeric' })
export const dateDM = (t: number) => new Date(t).toLocaleDateString('nl-NL', { day: 'numeric', month: 'short' }).replace('.', '')

export const WEEKDAYS = ['maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag', 'zondag']

export function duration(minutes: number): string {
  if (minutes < 1) return 'minder dan een minuut'
  if (minutes < 60) return `${nf(minutes)} minuten`
  const h = Math.floor(minutes / 60)
  const m = Math.round(minutes % 60)
  if (h >= 24 && minutes >= 48 * 60) return `${nf(minutes / 60)} uur`
  return m ? `${h} uur en ${m} min` : `${h} uur`
}

export function distance(meters: number): { value: string; unit: string } {
  if (meters < 1000) return { value: nf(meters), unit: 'meter' }
  return { value: meters < 10000 ? nf1(meters / 1000) : nf(meters / 1000), unit: 'km' }
}

/** Nederlands rapportcijfer: 1,0 – 10,0 */
export const gradeStr = (g: number) => nf1(g)

export function plural(n: number, one: string, many: string) {
  return Math.round(n) === 1 ? one : many
}
