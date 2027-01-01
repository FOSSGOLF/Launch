import { useEffect, useState } from 'react'
import { Icon } from './art'
import { basePages, clubName, pageNow, pagesThere, putting, statusText, tilesOf } from './metrics'
import { Panels, showPage, type Panel } from './Panels'
import { Align, Leveling, Starting } from './Setup'
import { Tiles } from './Tiles'
import { ask, change, currentShot, shotNumber, useUnit } from './unit'

const UNDO_MS = 6000

export function App() {
  const u = useUnit()
  const [panel, setPanel] = useState<Panel | null>(null)
  const [aligning, setAligning] = useState(false)
  const [skipped, setSkipped] = useState('')
  const [scale, setScale] = useState(1)
  const [, tick] = useState(0)

  useEffect(() => {
    const fit = () => setScale(Math.min(innerWidth / 1024, innerHeight / 600))
    fit()
    addEventListener('resize', fit)
    return () => removeEventListener('resize', fit)
  }, [])
  // Undo and "couldn't read" go away by themselves.
  useEffect(() => {
    const t = setTimeout(() => tick((n) => n + 1), UNDO_MS + 50)
    return () => clearTimeout(t)
  }, [u.deleted, u.failed])

  const there = pagesThere(u)
  const page = pageNow(u)
  const turn = (d: number) => showPage(there[(there.indexOf(page) + d + there.length) % there.length]!)
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const d = { ArrowUp: -1, ArrowDown: 1 }[e.key]
      if (d && !panel) turn(d)
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  })

  const shot = currentShot(u)
  const state = u.status?.state ?? 'starting', reason = u.status?.reason
  const body = ['hold_still', 'leveling'].includes(state) || (state === 'not_ready' && u.body.state === 'not_ready')
  const setup = body ? 'level' : aligning || state === 'aligning' ? 'align' : state === 'starting' || !u.connected ? 'start' : ''
  // Skipping lasts until the unit needs something else.
  const skip = () => setSkipped(setup)
  useEffect(() => { if (setup !== skipped) setSkipped('') }, [setup, skipped])
  const undo = u.deleted && Date.now() - u.deleted.at < UNDO_MS ? u.deleted : null
  const failed = Date.now() - u.failed < 4000
  const tiles = tilesOf(u, page)

  return (
    <div id="display" style={{ transform: `translate(-50%, -50%) scale(${scale})` }}>
      {setup && setup !== skipped ? (
        setup === 'align' ? <Align onDone={() => setAligning(false)} /> : setup === 'level' ? <Leveling onSkip={skip} /> : <Starting onSkip={skip} />
      ) : (
        <div id="app" inert={panel !== null}>
          <aside aria-label="Menu">
            <div className="mark"><svg viewBox="0 0 52 42" fill="currentColor" aria-hidden="true"><path d="M1 36 22 5h11L12 36zm17 0L35 11l6 9-11 16zm18 0 8-12 8 12z" /></svg></div>
            <button className="sel" aria-label="Displays" onClick={() => setPanel({ is: 'displays' })}><Icon name="grid" /></button>
            <button aria-label="Choose club" onClick={() => setPanel({ is: 'club' })}><Icon name="club" /></button>
            <button aria-label="Shot history" onClick={() => setPanel({ is: 'history' })}><Icon name="history" /></button>
            <button aria-label="Brightness" onClick={() => setPanel({ is: 'brightness' })}><Icon name="sun" /></button>
            <button id="gear" aria-label="Settings" onClick={() => setPanel({ is: 'settings' })}><Icon name="gear" /></button>
          </aside>
          <main>
            <header>
              <button id="pages" onClick={() => setPanel({ is: 'displays' })}>{basePages[page]!.name}<Icon name="down" /></button>
              <div className="sep" />
              <button id="club" onClick={() => setPanel({ is: 'club' })}><Icon name="club" />{clubName(u.settings?.club)}<Icon name="down" /></button>
              <div className="spacer" />
              <span id="status" role="status" className={u.working || state === 'reading' ? 'busy' : state === 'ready' ? 'good' : ''}>{failed ? 'Couldn’t read that one' : u.working ? 'Reading shot' : statusText(u)}</span>
              {u.status?.battery_pct != null && <span id="battery" className={u.status.battery_pct <= 15 ? 'low' : ''} aria-label={`Battery about ${u.status.battery_pct}%`}><b style={{ width: `${u.status.battery_pct}%` }} /></span>}
              {shot && <button id="shotInfo" onClick={() => setPanel({ is: 'history' })}>{u.pretend && <span className="demo">Pretend</span>}Shot {shotNumber(u, shot)}{shot.not_level ? <em>not level</em> : null}</button>}
              <button id="bin" aria-label="Delete this shot" disabled={!shot} onClick={() => shot && void ask('delete_shot', { timestamp: shot.timestamp })}><Icon name="bin" /></button>
            </header>
            <div id="stage">
              {putting(u) && !tiles.length && <p id="nothing">No putting numbers yet. Each one shows here once it’s been checked against the TrackMan.</p>}
              <Tiles tiles={tiles} shot={shot} page={page} onSwipe={turn} onTap={(index) => setPanel({ is: 'detail', index })} onHold={(index) => setPanel({ is: 'pick', index })} />
              <nav id="dots" aria-label="Change page">
                {there.length > 1 && <>
                  <button aria-label="Previous page" onClick={() => turn(-1)}><Icon name="up" /></button>
                  {there.map((i) => <button key={i} aria-label={basePages[i]!.name} aria-current={i === page ? 'page' : undefined} onClick={() => showPage(i)}><span /></button>)}
                  <button aria-label="Next page" onClick={() => turn(1)}><Icon name="down" /></button>
                </>}
              </nav>
            </div>
          </main>
        </div>
      )}
      {panel && <Panels panel={panel} go={setPanel} page={page} align={() => setAligning(true)} />}
      {undo && <div id="toast" className="undo" role="status">Shot deleted<button onClick={() => { void ask('restore_shot', { timestamp: undo.timestamp }); change({ deleted: null }) }}>Undo</button></div>}
      {reason === 'safe_to_turn_off' && <div id="off"><h1>Safe to press the red button</h1></div>}
      <div id="shade" style={{ opacity: ((100 - (u.settings?.brightness ?? 100)) * 8) / 1000 }} />
    </div>
  )
}
