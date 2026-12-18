import { useRef, useState } from 'react'

export function Landing({ onFiles, onDemo, error }: { onFiles: (files: File[]) => void; onDemo: () => void; error: string | null }) {
  const input = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)

  const take = (list: FileList | null) => {
    if (!list || !list.length) return
    onFiles(Array.from(list))
  }

  return (
    <div className="landing grid-paper">
      <div className="landing__inner">
        <div className="landing__meta">
          <strong>TikTok Wrapped</strong>
          <span>het rapport, nagekeken met rode pen</span>
        </div>

        <div className="landing__hero">
        <div className="landing__copy">
        <h1>
          Jouw TikTok&shy;jaar,
          <span className="squeeze">beoordeeld door een docent die er klaar mee is.</span>
          <span className="landing__grade" aria-hidden>
            3,2
            <svg viewBox="0 0 100 100" preserveAspectRatio="none">
              <path d="M18 30 C 30 4, 86 6, 92 44 C 98 80, 40 96, 14 72 C 0 58, 8 38, 26 26" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
            </svg>
          </span>
        </h1>

        <p className="landing__lead">
          Hoeveel uur je weggooide, hoe laat je nog wakker lag, wat je om drie uur ’s nachts zocht. Elke stat krijgt een cijfer, elke zonde een opmerking in de kantlijn. <em>Je bent gewaarschuwd.</em>
        </p>
        </div>

        <div className="landing__action">

        <div
          className={`dropzone${over ? ' is-over' : ''}`}
          onDragOver={(e) => { e.preventDefault(); setOver(true) }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => { e.preventDefault(); setOver(false); take(e.dataTransfer.files) }}
        >
          <p className="dropzone__title">Lever je TikTok-data in</p>
          <p className="dropzone__hint">Sleep het ZIP-bestand van TikTok hierheen, of kies het. Losse <b>user_data_tiktok.json</b> mag ook.</p>
          <div className="dropzone__actions">
            <button type="button" className="btn btn--pen" onClick={() => input.current?.click()}>Kies bestand</button>
            <button type="button" className="link-btn" onClick={onDemo}>Eerst de demo bekijken</button>
          </div>
          <input
            ref={input}
            type="file"
            accept=".zip,.json,.txt,application/zip,application/json,text/plain"
            multiple
            hidden
            onChange={(e) => { take(e.target.files); e.target.value = '' }}
          />
          {error && <p className="dropzone__err" role="alert">{error}</p>}
        </div>

        <p className="privacy-line">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden><rect x="4" y="10" width="16" height="11" rx="2.5" /><path d="M8 10V7a4 4 0 0 1 8 0v3" /></svg>
          <span>Alles gebeurt in je eigen browser. Je data wordt nergens heen gestuurd of opgeslagen; als je dit tabblad sluit, is het weg.</span>
        </p>
        </div>
        </div>

        <section className="howto" aria-labelledby="howto-title">
          <h2 id="howto-title">Zo vraag je je data op</h2>
          <ol>
            <li>Open TikTok en ga naar je <b>profiel</b>. Tik rechtsboven op het menu <b>☰</b>.</li>
            <li>Ga naar <span className="path">Instellingen en privacy → Account → Je gegevens downloaden</span>.</li>
            <li>Kies <b>Alle gegevens</b> en als bestandsformaat <b>JSON</b>. Tik op <b>Gegevens aanvragen</b>.</li>
            <li>Wacht tot TikTok klaar is: dat duurt meestal een paar uur, soms een paar dagen. Je krijgt een melding.</li>
            <li>Download het bestand onder het tabblad <b>Gegevens downloaden</b> en lever het hierboven in. Niet uitpakken; het ZIP-bestand werkt prima.</li>
          </ol>
        </section>

        <p className="landing__foot">
          Onofficieel fanproject, niet van of verbonden aan TikTok of ByteDance. Tijden in je export staan in UTC en worden omgerekend naar de tijdzone van dit apparaat. Kijktijd is een schatting.
        </p>
      </div>
    </div>
  )
}
