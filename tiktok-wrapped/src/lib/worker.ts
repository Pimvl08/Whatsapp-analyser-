/// <reference lib="webworker" />
// Draait in een Web Worker zodat de animaties doorlopen terwijl we een
// (soms honderden MB groot) exportbestand uitpakken en doorzoeken.

import { unzipSync } from 'fflate'
import { finalize, normalizeTree, parseTxtFile } from './normalize'
import { emptyNormalized, type Normalized, type WorkerRequest, type WorkerResponse } from './types'
import { makeDemoExport } from './demo'

const post = (m: WorkerResponse) => (self as unknown as Worker).postMessage(m)

const decoder = new TextDecoder('utf-8')

function stripBom(s: string) {
  return s.charCodeAt(0) === 0xfeff ? s.slice(1) : s
}

async function handleFiles(files: File[]): Promise<Normalized> {
  const jsonTexts: { name: string; text: string }[] = []
  const txtTexts: { name: string; text: string }[] = []

  for (const file of files) {
    const name = file.name
    const lower = name.toLowerCase()
    if (lower.endsWith('.zip')) {
      post({ type: 'progress', step: 'ZIP uitpakken' })
      const buf = new Uint8Array(await file.arrayBuffer())
      let entries: Record<string, Uint8Array>
      try {
        entries = unzipSync(buf, {
          filter: (f) => /\.(json|txt)$/i.test(f.name) && !f.name.startsWith('__MACOSX'),
        })
      } catch {
        throw new Error('Dit ZIP-bestand kon niet worden uitgepakt. Is de download compleet? Probeer het opnieuw te downloaden bij TikTok.')
      }
      for (const [entryName, data] of Object.entries(entries)) {
        const text = stripBom(decoder.decode(data))
        if (/\.json$/i.test(entryName)) jsonTexts.push({ name: entryName, text })
        else txtTexts.push({ name: entryName, text })
      }
    } else if (lower.endsWith('.json')) {
      jsonTexts.push({ name, text: stripBom(await file.text()) })
    } else if (lower.endsWith('.txt')) {
      txtTexts.push({ name: (file as File & { webkitRelativePath?: string }).webkitRelativePath || name, text: stripBom(await file.text()) })
    }
  }

  if (!jsonTexts.length && !txtTexts.length) {
    throw new Error('Geen TikTok-data gevonden. Upload het ZIP-bestand van TikTok, of het bestand user_data_tiktok.json daaruit.')
  }

  // JSON heeft voorrang: als die er is, negeren we losse TXT-bestanden
  if (jsonTexts.length) {
    const out = emptyNormalized('json')
    for (const { name, text } of jsonTexts) {
      post({ type: 'progress', step: `${name.split('/').pop()} lezen` })
      let root: unknown
      try {
        root = JSON.parse(text)
      } catch {
        if (jsonTexts.length === 1) throw new Error(`${name.split('/').pop()} is geen geldige JSON. Vraag je data opnieuw aan en kies "JSON" als formaat.`)
        continue
      }
      post({ type: 'progress', step: 'Je zonden catalogiseren' })
      normalizeTree(root, 'json', out)
    }
    return finalize(out)
  }

  post({ type: 'progress', step: 'TXT-bestanden lezen' })
  const out = emptyNormalized('txt')
  for (const { name, text } of txtTexts) {
    normalizeTree(parseTxtFile(name, text), 'txt', out)
  }
  return finalize(out)
}

self.onmessage = async (e: MessageEvent<WorkerRequest>) => {
  const msg = e.data
  try {
    if (msg.type === 'demo') {
      post({ type: 'progress', step: 'Een nep-mens met echte problemen genereren' })
      const tree = makeDemoExport(msg.seed)
      const out = finalize(normalizeTree(tree, 'demo'))
      post({ type: 'done', data: out })
      return
    }
    const data = await handleFiles(msg.files)
    const total = data.watch.length + data.likes.length + data.searches.length + data.comments.length + data.dms.length + data.shares.length + data.logins.length
    if (total === 0) {
      throw new Error('Het bestand is gelezen, maar er staat geen kijk-, like- of zoekgeschiedenis in. Vraag bij TikTok "Alle gegevens" aan in JSON-formaat.')
    }
    post({ type: 'done', data })
  } catch (err) {
    post({ type: 'error', message: err instanceof Error ? err.message : String(err) })
  }
}
