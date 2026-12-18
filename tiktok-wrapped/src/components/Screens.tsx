import { useEffect, useState } from 'react'
import type { Normalized } from '../lib/types'
import type { Period } from '../lib/stats'
import { nf } from '../lib/format'

const LOADING_QUIPS = [
  'Rode pen aan het slijpen…',
  'Je 3-uur-’s-nachts-sessies tellen…',
  'Je zoekgeschiedenis lezen. Oei.',
  'Even pauze nemen. Dit is te veel.',
  'Cijfers verzinnen. Grapje. Of niet.',
  'Je reacties nakijken op spelling…',
]

export function Loading({ step }: { step: string }) {
  const [i, setI] = useState(0)
  useEffect(() => {
    const id = window.setInterval(() => setI((x) => (x + 1) % LOADING_QUIPS.length), 1400)
    return () => clearInterval(id)
  }, [])
  return (
    <div className="loading" role="status" aria-live="polite">
      <div>
        <svg className="loading__pen" viewBox="0 0 120 120" aria-hidden>
          <path d="M20 70 C 30 20, 90 20, 100 60 C 108 96, 40 108, 24 80 M 30 90 L 96 34" />
        </svg>
        <h2>Aan het nakijken</h2>
        <p>{LOADING_QUIPS[i]}</p>
        <p className="loading__step">{step}</p>
      </div>
    </div>
  )
}

export function Ready({ data, periods, onStart, onBack }: { data: Normalized; periods: Period[]; onStart: (p: Period) => void; onBack: () => void }) {
  const [sel, setSel] = useState(periods[0].key)
  const p = periods.find((x) => x.key === sel) ?? periods[0]
  const counts = [
    data.watch.length && `${nf(data.watch.length)} bekeken video's`,
    data.likes.length && `${nf(data.likes.length)} likes`,
    data.searches.length && `${nf(data.searches.length)} zoekopdrachten`,
    data.comments.length && `${nf(data.comments.length)} reacties`,
    data.dms.length && `${nf(data.dms.length)} DM's`,
  ].filter(Boolean) as string[]
  return (
    <div className="ready grid-paper">
      <div className="ready__card">
        <span className="ready__stamp" aria-hidden>nagekeken</span>
        <h2>{data.username ? `@${data.username}, je` : 'Je'} rapport ligt klaar.</h2>
        <p>Gevonden in je export: {counts.join(', ')}.</p>
        <ul className="ready__found" aria-label="Herkende onderdelen">
          {data.found.slice(0, 12).map((f) => <li key={f}>{f}</li>)}
        </ul>
        {periods.length > 1 && (
          <>
            <p className="ready__label">Welk schooljaar wil je zien?</p>
            <div className="chips" role="group" aria-label="Periode">
              {periods.map((x) => (
                <button key={x.key} type="button" className="chip" aria-pressed={x.key === sel} onClick={() => setSel(x.key)}>
                  {x.key === 'all' ? 'Alles' : x.label}
                </button>
              ))}
            </div>
          </>
        )}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 16, alignItems: 'center' }}>
          <button type="button" className="btn btn--pen" onClick={() => onStart(p)}>Open mijn rapport</button>
          <button type="button" className="link-btn" onClick={onBack}>Ander bestand</button>
        </div>
        <p className="small-print" style={{ marginTop: 16 }}>Met geluid is het leuker. Zet het uit met het luidspreker-icoon rechtsboven.</p>
      </div>
    </div>
  )
}
