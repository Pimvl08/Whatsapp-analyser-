import { useCallback, useEffect, useRef, useState } from 'react'
import type { Normalized, WorkerRequest, WorkerResponse } from './lib/types'
import { availablePeriods, computeStats, type Period, type Stats } from './lib/stats'
import { setSoundEnabled } from './lib/sound'
import { Landing } from './components/Landing'
import { Loading, Ready } from './components/Screens'
import { Story } from './components/Story'

type Phase =
  | { name: 'landing'; error: string | null }
  | { name: 'loading'; step: string }
  | { name: 'ready'; data: Normalized; periods: Period[] }
  | { name: 'story'; data: Normalized; stats: Stats }

export default function App() {
  const [phase, setPhase] = useState<Phase>({ name: 'landing', error: null })
  const worker = useRef<Worker | null>(null)

  useEffect(() => {
    try { setSoundEnabled(localStorage.getItem('rapport-sound') !== '0') } catch { /* privémodus */ }
    return () => worker.current?.terminate()
  }, [])

  const run = useCallback((req: WorkerRequest) => {
    worker.current?.terminate()
    const w = new Worker(new URL('./lib/worker.ts', import.meta.url), { type: 'module' })
    worker.current = w
    setPhase({ name: 'loading', step: 'Bestand openen' })
    const started = performance.now()
    w.onmessage = (e: MessageEvent<WorkerResponse>) => {
      const m = e.data
      if (m.type === 'progress') setPhase({ name: 'loading', step: m.step })
      else if (m.type === 'error') {
        setPhase({ name: 'landing', error: m.message })
        w.terminate()
      } else {
        // Even laten zweten: het laadscherm is deel van de grap
        const wait = Math.max(0, 1600 - (performance.now() - started))
        window.setTimeout(() => setPhase({ name: 'ready', data: m.data, periods: availablePeriods(m.data) }), wait)
        w.terminate()
      }
    }
    w.onerror = () => {
      setPhase({ name: 'landing', error: 'Er ging iets mis bij het lezen van je bestand. Probeer het nog eens, of gebruik het JSON-formaat.' })
      w.terminate()
    }
    w.postMessage(req)
  }, [])

  const reset = useCallback(() => setPhase({ name: 'landing', error: null }), [])

  useEffect(() => {
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', phase.name === 'loading' ? '#17133f' : '#f2f5fa')
    window.scrollTo(0, 0)
  }, [phase.name])

  switch (phase.name) {
    case 'landing':
      return <Landing error={phase.error} onFiles={(files) => run({ type: 'files', files })} onDemo={() => run({ type: 'demo', seed: 20261218 })} />
    case 'loading':
      return <Loading step={phase.step} />
    case 'ready':
      return (
        <Ready
          data={phase.data}
          periods={phase.periods}
          onBack={reset}
          onStart={(p) => {
            setSoundEnabled((() => { try { return localStorage.getItem('rapport-sound') !== '0' } catch { return true } })())
            setPhase({ name: 'story', data: phase.data, stats: computeStats(phase.data, p) })
          }}
        />
      )
    case 'story':
      return <Story stats={phase.stats} onNewData={reset} />
  }
}
