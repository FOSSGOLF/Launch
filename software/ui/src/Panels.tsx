// Everything that opens over the tiles: pages, clubs, history, brightness, settings and one number's last shots.
import { useEffect, useState, type ReactNode } from 'react'
import { Face, Flight, Icon } from './art'
import { allowed, basePages, clubName, clubs, groups, hitText, layouts, metrics, pagesThere, putting, text, tilesOf, valueOf, word } from './metrics'
import { grid } from './Tiles'
import { ask, change, currentShot, now, savePages, shotNumber, useUnit, type Pages, type Shot } from './unit'

export type Panel =
  | { is: 'displays' } | { is: 'club' } | { is: 'history' } | { is: 'brightness' } | { is: 'settings'; tab?: 'tiles' | 'unit' }
  | { is: 'pick'; index: number; back?: boolean } | { is: 'detail'; index: number } | { is: 'tags'; shot: Shot } | { is: 'pack' }
type Go = (p: Panel | null) => void

export function Dialog({ title, small, back, close, children }: { title: string; small?: boolean; back?: () => void; close: () => void; children: ReactNode }) {
  useEffect(() => {
    const key = (e: KeyboardEvent) => e.key === 'Escape' && close()
    window.addEventListener('keydown', key)
    return () => window.removeEventListener('keydown', key)
  })
  return (
    <div id="modal" onClick={(e) => e.target === e.currentTarget && close()}>
      <section id="panel" className={small ? 'small' : ''} role="dialog" aria-modal="true" aria-label={title}>
        <div className="head row">
          {back && <button className="close" aria-label="Go back" onClick={back}><Icon name="left" /></button>}
          <h2>{title}</h2><div className="spacer" />
          <button className="close" aria-label="Close" onClick={close}><Icon name="close" /></button>
        </div>
        <div className="content">{children}</div>
      </section>
    </div>
  )
}

const Tabs = <T extends string>({ of, on, pick }: { of: [T, string][]; on: T; pick: (t: T) => void }) => (
  <div className="tabs">{of.map(([k, name]) => <button key={k} className={k === on ? 'on' : ''} aria-pressed={k === on} onClick={() => pick(k)}>{name}</button>)}</div>
)
const Opt = ({ on, children, ...rest }: { on?: boolean; children: ReactNode } & React.ButtonHTMLAttributes<HTMLButtonElement>) => (
  <button {...rest} className={`opt ${on ? 'chosen' : ''} ${rest.className ?? ''}`} aria-pressed={on}>{children}</button>
)

/** The pages as they are now, with room for one change. */
export function editPages(edit: (p: Pages) => void) {
  const saved = now().pages
  const p: Pages = structuredClone(saved ?? { page: 0, pages: basePages.map(({ count, tiles }) => ({ count, tiles })) })
  for (const { count, tiles } of basePages.slice(p.pages.length)) p.pages.push({ count, tiles }) // saved before there was this page
  edit(p)
  savePages(p)
}
export const showPage = (page: number) => (putting(now()) ? change({ puttPage: page }) : editPages((p) => (p.page = page)))

export function Panels({ panel, go, page, align }: { panel: Panel; go: Go; page: number; align: () => void }) {
  const u = useUnit()
  const shot = currentShot(u)
  const close = () => go(null)
  const showing = tilesOf(u, page)

  switch (panel.is) {
    case 'displays':
      return (
        <Dialog title="Displays" small close={close}><div className="list">
          {pagesThere(u).map((i) => <Opt key={i} on={i === page} onClick={() => { showPage(i); close() }}>{basePages[i]!.name}{i === page && <Icon name="check" />}</Opt>)}
          <button className="soft" onClick={() => go({ is: 'settings', tab: 'tiles' })}><Icon name="gear" />Display settings</button>
        </div></Dialog>
      )
    case 'club':
      return (
        <Dialog title="Choose club" close={close}><div className="choices four">
          {clubs.map(([id, name]) => <Opt key={id} on={id === u.settings?.club} onClick={() => { void ask('set_club', { club: id }); close() }}>{name}</Opt>)}
        </div></Dialog>
      )
    case 'brightness':
      return <Brightness close={close} />
    case 'history':
      return <History go={go} />
    case 'tags':
      return <ShotTags shot={panel.shot} go={go} />
    case 'pack':
      return (
        <Dialog title="Pack up?" small close={close} back={() => go({ is: 'settings', tab: 'unit' })}>
          <p className="sub">Hold the unit up. The feet fold in, then it turns off. Keep the power on until the screen says it’s safe.</p>
          <div className="list"><button className="cta" onClick={() => { void ask('body', { do: 'pack_up' }); close() }}>Fold the feet and turn off</button><button className="soft" onClick={close}>Cancel</button></div>
        </Dialog>
      )
    case 'settings':
      return (
        <Dialog title="Settings" close={close}>
          <Tabs of={[['tiles', 'Tiles'], ['unit', 'Unit']]} on={panel.tab ?? 'tiles'} pick={(tab) => go({ is: 'settings', tab })} />
          {panel.tab === 'unit' ? <UnitSettings go={go} align={align} /> : <TileSettings go={go} page={page} />}
        </Dialog>
      )
    case 'pick': {
      const old = showing[panel.index]
      return <Pick old={old} page={page} go={go} back={panel.back} />
    }
    case 'detail': {
      const k = showing[panel.index]
      if (!k) return null
      return (
        <Dialog title={`${metrics[k]!.name}${shot ? ` · Shot ${shotNumber(u, shot)}` : ''}`} small close={close}>
          <Detail metric={k} shot={shot} />
          <button className="cta wide" onClick={() => go({ is: 'pick', index: panel.index })}><Icon name="edit" />Change tile</button>
        </Dialog>
      )
    }
  }
}

function Pick({ old, page, go, back }: { old: string | undefined; page: number; go: Go; back?: boolean }) {
  const u = useUnit()
  // Only what may be shown. A group with nothing in it isn't there.
  const there = Object.entries(groups).map(([name, g]) => [name, Object.keys(g).filter((k) => allowed(u, k, page))] as const).filter(([, k]) => k.length)
  const [tab, setTab] = useState(there.find(([, k]) => old && k.includes(old))?.[0] ?? there[0]?.[0] ?? '')
  const done = () => go(back ? { is: 'settings', tab: 'tiles' } : null)
  return (
    <Dialog title={old ? `Change tile · ${metrics[old]!.name}` : 'Choose a tile'} close={() => go(null)} back={back ? done : undefined}>
      <Tabs of={there.map(([n]) => [n, n])} on={tab} pick={setTab} />
      <h3>{basePages[page]!.name}</h3>
      <div className="choices">
        {there.find(([n]) => n === tab)?.[1].map((k) => (
          <Opt key={k} on={k === old} onClick={() => {
            editPages((p) => {
              const tiles = p.pages[page]!.tiles, a = tiles.indexOf(old ?? ''), b = tiles.indexOf(k)
              if (a >= 0 && b >= 0) [tiles[a], tiles[b]] = [k, old!] // already on the page, so they trade places
              else if (a >= 0) tiles[a] = k
              else if (b < 0) tiles.push(k)
            })
            done()
          }}>{metrics[k]!.name}{k === old && <Icon name="check" />}</Opt>
        ))}
      </div>
    </Dialog>
  )
}

function TileSettings({ go, page }: { go: Go; page: number }) {
  const u = useUnit()
  const showing = tilesOf(u, page), count = u.pages?.pages[page]?.count ?? basePages[page]!.count
  return <>
    <h3>Page</h3>
    <Tabs of={pagesThere(u).map((i) => [String(i), basePages[i]!.name])} on={String(page)} pick={(i) => showPage(Number(i))} />
    <h3>Tiles on this page</h3>
    <div className="layouts">{layouts.map((n) => <Opt key={n} on={n === count} aria-label={`${n} tiles`} onClick={() => editPages((p) => (p.pages[page]!.count = n))}>{n}</Opt>)}</div>
    <h3>Tap a tile to change it</h3>
    <div className="preview">
      <div {...grid(showing.length === 5 ? 6 : showing.length === 7 ? 8 : showing.length)}>{showing.map((k, i) => <Opt key={k} onClick={() => go({ is: 'pick', index: i, back: true })}>{metrics[k]!.name}</Opt>)}</div>
      <div className="list">
        <button className="soft" onClick={() => editPages((p) => (p.pages[page] = { count: basePages[page]!.count, tiles: [...basePages[page]!.tiles] }))}>Reset page</button>
        <button className="cta" onClick={() => go(null)}>Done</button>
      </div>
    </div>
  </>
}

const FT = 0.3048
function UnitSettings({ go, align }: { go: Go; align: () => void }) {
  const u = useUnit(), s = u.settings, d = u.distances
  const [said, setSaid] = useState('')
  if (!s) return <p className="sub">Not connected.</p>
  const tell = async (event: string, data: object, done = '') => {
    const r = await ask(event, data)
    setSaid(r.ok ? done : (r.error ?? 'That didn’t work'))
  }
  const tag = (data: object) => void tell('set_tags', data)
  const set = (data: object) => void tell('change_settings', data)
  const far = (key: 'ball_m' | 'net_m', by: number) => void tell('change_distances', { [key]: Math.round(((d?.[key] ?? 0) / FT + by) * 4) / 4 * FT }, 'Used after the next start')
  return (
    <div className="lines">
      <Line name="Place"><Opt on={s.location === 'indoor'} onClick={() => tag({ location: 'indoor' })}>Indoor</Opt><Opt on={s.location === 'outdoor'} onClick={() => tag({ location: 'outdoor' })}>Outdoor</Opt></Line>
      <Line name="Ball"><Opt on={s.ball_type === 'rct'} onClick={() => tag({ ball_type: 'rct' })}>RCT</Opt><Opt on={s.ball_type === 'normal'} onClick={() => tag({ ball_type: 'normal' })}>Normal</Opt></Line>
      <Line name="Dots on the ball"><Opt on={s.ball_dots} onClick={() => tag({ ball_dots: true })}>Yes</Opt><Opt on={!s.ball_dots} onClick={() => tag({ ball_dots: false })}>No</Opt></Line>
      <Line name="Green speed"><GreenSpeed value={s.green_speed_ft} set={(green_speed_ft) => tag({ green_speed_ft })} /></Line>
      <Line name="Golfer"><Opt on={s.hand === 'right'} onClick={() => set({ hand: 'right' })}>Right-handed</Opt><Opt on={s.hand === 'left'} onClick={() => set({ hand: 'left' })}>Left-handed</Opt></Line>
      <Line name="Target line"><span>{s.target_line_deg === 0 ? 'Straight ahead' : `${Math.abs(s.target_line_deg).toFixed(1)}° ${s.target_line_deg > 0 ? 'right' : 'left'}`}</span><button className="soft" onClick={() => { go(null); align() }}><Icon name="aim" />Align</button></Line>
      <Line name="Leveling wait"><Step value={`${s.level_wait_s} s`} less={() => set({ level_wait_s: s.level_wait_s - 1 })} more={() => set({ level_wait_s: s.level_wait_s + 1 })} atLeast={s.level_wait_s <= 5} atMost={s.level_wait_s >= 10} name="Leveling wait" /></Line>
      <Line name="Unit to ball"><Step value={d ? `${(d.ball_m / FT).toFixed(2)} ft` : '–'} less={() => far('ball_m', -0.25)} more={() => far('ball_m', 0.25)} name="Unit to ball" /></Line>
      <Line name="Unit to net"><Step value={d ? `${(d.net_m / FT).toFixed(2)} ft` : '–'} less={() => far('net_m', -0.25)} more={() => far('net_m', 0.25)} name="Unit to net" /></Line>
      <Line name="Feet"><button className="soft" onClick={() => void tell('body', { do: 'feet_down' }, 'Hold the unit up')}>Feet down</button><button className="soft" onClick={() => go({ is: 'pack' })}>Pack up</button></Line>
      {said && <p className="sub said" role="status">{said}</p>}
    </div>
  )
}
const Line = ({ name, children }: { name: string; children: ReactNode }) => <div className="line-item" role="group" aria-label={name}><span>{name}</span><div className="row">{children}</div></div>
const Step = ({ value, less, more, name, atLeast, atMost }: { value: string; less: () => void; more: () => void; name: string; atLeast?: boolean; atMost?: boolean }) => <>
  <button className="soft" aria-label={`${name}, less`} disabled={atLeast} onClick={less}>−</button><strong className="step">{value}</strong><button className="soft" aria-label={`${name}, more`} disabled={atMost} onClick={more}>+</button>
</>

/** A stimpmeter's number. It only decides how far a putt would roll. */
const GreenSpeed = ({ value, set }: { value: number; set: (v: number) => void }) =>
  <Step value={`${value.toFixed(1)} ft`} less={() => set(Math.max(6, value - 0.5))} more={() => set(Math.min(14, value + 0.5))} atLeast={value <= 6} atMost={value >= 14} name="Green speed" />

function Brightness({ close }: { close: () => void }) {
  const u = useUnit(), level = u.settings?.brightness ?? 100
  return (
    <Dialog title="Screen brightness" small close={close}>
      <div className="row"><Icon name="sun" />
        <input type="range" min="20" max="100" value={level} aria-label="Brightness" onChange={(e) => {
          const brightness = Number(e.target.value)
          if (u.settings) change({ settings: { ...u.settings, brightness } })
          void ask('change_settings', { brightness })
        }} /><strong>{level}%</strong></div>
      <button className="cta wide" onClick={close}>Done</button>
    </Dialog>
  )
}

const when = (timestamp: string) => {
  const t = new Date(timestamp), today = t.toDateString() === new Date().toDateString()
  return today ? t.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) : t.toLocaleDateString([], { month: 'short', day: 'numeric' })
}
function History({ go }: { go: Go }) {
  const u = useUnit()
  const [old, setOld] = useState<{ shots: Shot[]; deleted: Shot[] } | null>(null)
  const [tab, setTab] = useState<'shots' | 'deleted'>('shots')
  const load = async () => {
    const r = await ask('get_history')
    if (r.ok) setOld(r as unknown as { shots: Shot[]; deleted: Shot[] })
  }
  useEffect(() => void load(), [u.shots])
  const rows = old?.[tab] ?? []
  const columns = putting(u) ? ['roll', 'ball', 'direction'] : ['carry', 'ball', allowed(u, 'spin') ? 'spin' : 'club']
  return (
    <Dialog title="Shot history" close={() => go(null)}>
      <Tabs of={[['shots', 'Shots'], ['deleted', `Deleted${old?.deleted.length ? ` (${old.deleted.length})` : ''}`]]} on={tab} pick={setTab} />
      <div className="history historyTitle"><span>Shot</span><span>Club</span>{columns.map((k) => <span key={k}>{metrics[k]!.name}</span>)}<span /></div>
      <div className="list">
        {rows.map((s) => {
          const n = shotNumber(u, s)
          return (
            <div className="historyRow" key={s.timestamp}>
              <Opt className="history" disabled={tab === 'deleted' || !n} on={s.timestamp === currentShot(u)?.timestamp} onClick={() => { change({ picked: s.timestamp }); go(null) }}>
                <span>{n ? `#${n}` : when(s.timestamp)}</span><span>{clubName(s.club)}</span>{columns.map((k) => <span key={k}>{text(s, k)}</span>)}
              </Opt>
              {tab === 'shots' ? <>
                <button className="soft" aria-label="Fix its tags" onClick={() => go({ is: 'tags', shot: s })}><Icon name="edit" /></button>
                <button className="soft" aria-label="Delete" onClick={() => void ask('delete_shot', { timestamp: s.timestamp }).then(load)}><Icon name="bin" /></button>
              </> : <button className="soft" onClick={() => void ask('restore_shot', { timestamp: s.timestamp }).then(load)}>Bring back</button>}
            </div>
          )
        })}
        {!rows.length && <p className="sub">{tab === 'shots' ? 'No shots yet.' : 'Nothing deleted.'}</p>}
      </div>
    </Dialog>
  )
}

function ShotTags({ shot, go }: { shot: Shot; go: Go }) {
  const [s, setS] = useState(shot)
  const fix = (tags: Partial<Shot>) => {
    setS({ ...s, ...tags } as Shot)
    void ask('set_shot_tags', { timestamp: s.timestamp, ...tags })
  }
  return (
    <Dialog title="Fix its tags" small close={() => go(null)} back={() => go({ is: 'history' })}><div className="lines">
      <Line name="Place"><Opt on={s.location === 'indoor'} onClick={() => fix({ location: 'indoor' })}>Indoor</Opt><Opt on={s.location === 'outdoor'} onClick={() => fix({ location: 'outdoor' })}>Outdoor</Opt></Line>
      <Line name="Ball"><Opt on={s.ball_type === 'rct'} onClick={() => fix({ ball_type: 'rct' })}>RCT</Opt><Opt on={s.ball_type === 'normal'} onClick={() => fix({ ball_type: 'normal' })}>Normal</Opt></Line>
      {s.club === 'putter' && <Line name="Green speed"><GreenSpeed value={s.green_speed_ft ?? 10} set={(green_speed_ft) => fix({ green_speed_ft })} /></Line>}
      <Line name="Dots"><Opt on={s.ball_dots} onClick={() => fix({ ball_dots: true })}>Yes</Opt><Opt on={!s.ball_dots} onClick={() => fix({ ball_dots: false })}>No</Opt></Line>
    </div></Dialog>
  )
}

/** This number over the last shots with the club. Practice swings and deleted shots aren't in it. */
function Detail({ metric, shot }: { metric: string; shot: Shot | undefined }) {
  const u = useUnit()
  const { unit, kind } = metrics[metric]!
  if (kind === 'impact') return <><div className="bigArt"><Face shot={shot} club={u.settings?.club} /></div>{hitText(shot) && <p className="sub center">{hitText(shot)}</p>}</>
  if (kind === 'flight') return <div className="bigArt"><Flight shot={shot} /></div>
  const shots = u.shots.filter((s) => s.club === shot?.club && !s.practice_swing && valueOf(s, metric) !== null).slice(-12)
  const all = shots.map((s) => valueOf(s, metric)!), lo = Math.min(...all), hi = Math.max(...all)
  const spots = all.map((n, i) => [all.length === 1 ? 240 : 13 + (454 * i) / (all.length - 1), hi === lo ? 57 : 98 - (82 * (n - lo)) / (hi - lo)] as const)
  const v = valueOf(shot, metric)
  return <>
    <div className="detailMetric">{text(shot, metric)}<small> {v === null ? 'not read' : unit}{v !== null && ['side', 'offset', 'height'].includes(kind) ? ` · ${word(metric, v, shot?.hand ?? 'right')}` : ''}</small></div>
    <h3>{clubName(shot?.club)} · {shots.length} shot{shots.length === 1 ? '' : 's'}</h3>
    {shots.length > 0 && <svg viewBox="0 0 480 132" style={{ width: '100%', display: 'block' }} role="img" aria-label="The last shots">
      <path stroke="#3c444a" strokeDasharray="3 4" d="M12 16H468M12 57H468M12 98H468" />
      <polyline points={spots.map((p) => p.join()).join(' ')} fill="none" stroke="var(--accent)" strokeWidth="2.3" />
      {spots.map(([x, y], i) => <g key={i}><circle cx={x} cy={y} r={shots[i] === shot ? 6 : 3.5} fill={shots[i] === shot ? 'white' : 'var(--accent)'} /><text x={x} y="124" fill="#b8c1c5" fontSize="11.5" textAnchor="middle">{shotNumber(u, shots[i]!)}</text></g>)}
    </svg>}
  </>
}
