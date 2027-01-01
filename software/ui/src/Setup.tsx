// The pages before the first shot: starting, leveling, and the alignment screen.
import { useEffect, useRef, useState } from 'react'
import { Icon } from './art'
import { statusText } from './metrics'
import { ask, useUnit } from './unit'

export function Starting({ onSkip }: { onSkip: () => void }) {
  const u = useUnit()
  const steps: [string, boolean][] = [
    ['Leveling', !u.body.state || u.body.state === 'level'],
    ['Radar', u.connected && !!u.status && !['starting', 'not_ready'].includes(u.status.state)],
  ]
  return (
    <section className="setup" aria-label="Starting">
      <h1>{statusText(u)}</h1>
      <ul className="steps">{steps.map(([name, done]) => <li key={name} className={done ? 'done' : ''}>{done ? <Icon name="check" /> : <b />}{name}</li>)}</ul>
      <button className="soft" onClick={onSkip}>See my numbers</button>
    </section>
  )
}

export function Leveling({ onSkip }: { onSkip: () => void }) {
  const u = useUnit()
  const { state, seconds_left, roll_deg, tilt_deg } = u.body
  const roll = roll_deg ?? 0, lean = (tilt_deg ?? 10) - 10
  const near = (v: number) => Math.abs(v) < 0.15
  // The bubble floats to the high side, as in a spirit level.
  const x = 150 - Math.max(-1, Math.min(1, roll / 4)) * 95, y = 150 + Math.max(-1, Math.min(1, lean / 4)) * 95
  return (
    <section className="setup level" aria-label="Leveling">
      <svg viewBox="0 0 300 300" aria-hidden="true">
        <circle cx="150" cy="150" r="135" fill="#14181b" stroke="#3a4046" strokeWidth="3" />
        <path d="M150 15V285M15 150H285" stroke="#343a40" />
        <circle cx="150" cy="150" r="44" fill="none" stroke="#6d757c" strokeWidth="2" />
        <circle className="bubble" cx={x} cy={y} r="34" fill={near(roll) && near(lean) ? 'var(--accent)' : '#e6eaee'} opacity=".92" />
      </svg>
      <div>
        <h1>{statusText(u)}</h1>
        {state === 'hold_still' && seconds_left != null && <p className="count">{seconds_left}</p>}
        <p className="sub">{state === 'hold_still' ? 'The unit levels itself once it has been still.' : u.body.feet_moving ? 'The feet are moving.' : ''}</p>
        <dl><dt>Side to side</dt><dd>{roll_deg == null ? '–' : `${Math.abs(roll).toFixed(1)}°`}</dd><dt>Leaning back</dt><dd>{tilt_deg == null ? '–' : `${tilt_deg.toFixed(1)}° of 10°`}</dd></dl>
        <button className="soft" onClick={onSkip}>See my numbers</button>
      </div>
    </section>
  )
}

type Overlay = { size: [number, number]; line: [number, number][]; zone: [number, number][]; ball: [number, number] | null; ball_px: number | null }
type Alignment = { target_line_deg: number; place: string; light_ok: boolean; cameras: Overlay[]; calibrated: boolean }
/** The part of the picture around the hitting zone, with room above it for the target side. */
function near(c: Overlay): string {
  const w = 360, h = 316, middle = (axis: 0 | 1) => c.zone.reduce((sum, p) => sum + p[axis], 0) / Math.max(1, c.zone.length)
  const x = Math.max(0, Math.min(c.size[0] - w, middle(0) - w / 2)), y = Math.max(0, Math.min(c.size[1] - h, middle(1) - h * 0.72))
  return `${x} ${y} ${w} ${h}`
}
const places: Record<string, [string, boolean]> = {
  none: ['No ball found', false], in_zone: ['Ball in the hitting zone', true], too_close: ['Ball too close, move it toward the target', false],
  too_far: ['Ball too far, move it toward the unit', false], outside: ['Ball outside the hitting zone', false],
}

export function Align({ onDone }: { onDone: () => void }) {
  const u = useUnit()
  const [a, setA] = useState<Alignment | null>(null)
  const [frame, setFrame] = useState(0)
  const views = useRef<HTMLDivElement>(null), drag = useRef(false), sending = useRef(false)
  const turn = u.settings?.target_line_deg ?? 0

  useEffect(() => {
    let stop = false
    const look = async () => {
      const r = await ask('get_alignment')
      if (!stop && r.ok) setA(r as unknown as Alignment)
    }
    void look()
    const timer = setInterval(() => {
      void look()
      setFrame((f) => f + 1)
    }, 500)
    return () => {
      stop = true
      clearInterval(timer)
    }
  }, [turn])

  useEffect(() => {
    // As on the tiles: without this, the first tap after dragging the line is lost.
    const stop = (e: TouchEvent) => e.preventDefault(), el = views.current!
    el.addEventListener('touchmove', stop, { passive: false })
    return () => el.removeEventListener('touchmove', stop)
  }, [])

  const nudge = (by: number) => void ask('change_settings', { target_line_deg: Math.max(-10, Math.min(10, Math.round((turn + by) * 10) / 10)) })
  const pull = async (e: React.PointerEvent<SVGSVGElement>, camera: number) => {
    if (sending.current) return // one at a time, so the line never lags behind the finger
    const box = e.currentTarget.getBoundingClientRect(), view = e.currentTarget.viewBox.baseVal
    sending.current = true
    await ask('drag_line', { camera, x: ((e.clientX - box.left) / box.width) * view.width + view.x, y: ((e.clientY - box.top) / box.height) * view.height + view.y })
    sending.current = false
  }
  const [place, good] = places[a?.place ?? 'none'] ?? places.none!
  const points = (p: [number, number][]) => p.map((q) => q.join(',')).join(' ')
  const ready = u.status && !['starting', 'not_ready', 'hold_still', 'leveling'].includes(u.status.state)
  return (
    <section className="setup align" aria-label="Alignment">
      <header className="row"><h1>Target line</h1><span className="spacer" />
        <Chip good={!!ready} text={ready ? 'Level' : statusText(u)} />
        <Chip good={!!a?.light_ok && !!a.cameras.length} text={!a?.cameras.length ? 'No cameras' : a.light_ok ? 'Light good' : 'Low light'} />
        <Chip good={good} text={place} />
      </header>
      <div className="views" ref={views}>
        {a?.cameras.length ? a.cameras.map((c, i) => (
          <figure key={i}>
            <svg viewBox={near(c)} role="img" aria-label={`Camera ${i + 1}, drag the line onto the target`}
              onPointerDown={(e) => { drag.current = true; e.currentTarget.setPointerCapture(e.pointerId); void pull(e, i) }}
              onPointerMove={(e) => { if (drag.current) void pull(e, i) }}
              onPointerUp={(e) => { drag.current = false; void pull(e, i) }}>
              <image href={`/camera/${i}?${frame}`} width={c.size[0]} height={c.size[1]} />
              <polygon className={good ? 'zone good' : 'zone'} points={points(c.zone)} />
              <polyline className="line" points={points(c.line)} />
              {c.ball && c.ball_px && <circle className={good ? 'ball good' : 'ball'} cx={c.ball[0]} cy={c.ball[1]} r={c.ball_px + 5} />}
            </svg>
            <figcaption>{i === 0 ? 'Left camera' : 'Right camera'}</figcaption>
          </figure>
        )) : <p className="sub none">No camera pictures. The line can still be turned with the buttons. Straight ahead runs through the angle radar.</p>}
      </div>
      <footer className="row">
        <button className="soft" aria-label="Turn left" onClick={() => nudge(-0.1)}><Icon name="left" />0.1°</button>
        <strong className="turn">{turn === 0 ? 'Straight ahead' : `${Math.abs(turn).toFixed(1)}° ${turn > 0 ? 'right' : 'left'}`}</strong>
        <button className="soft" aria-label="Turn right" onClick={() => nudge(0.1)}>0.1°<Icon name="right" /></button>
        <button className="soft" disabled={turn === 0} onClick={() => void ask('change_settings', { target_line_deg: 0 })}>Straight ahead</button>
        <span className="spacer" />
        <button className="cta" onClick={() => { void ask('change_settings', { aligned: true }); onDone() }}><Icon name="check" />Done</button>
      </footer>
    </section>
  )
}
const Chip = ({ good, text }: { good: boolean; text: string }) => <span className={`chip ${good ? 'good' : ''}`}>{text}</span>
