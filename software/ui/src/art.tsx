// The drawings inside tiles. The shapes are from the owner's design.
import { useId } from 'react'
import { headOf } from './clubheads'
import { hasHit, valueOf, word } from './metrics'
import type { Shot } from './unit'

const paths: Record<string, string> = {
  grid: 'M4.4 3h4.2q1.4 0 1.4 1.4v4.2q0 1.4-1.4 1.4H4.4Q3 10 3 8.6V4.4Q3 3 4.4 3zM15.4 3h4.2q1.4 0 1.4 1.4v4.2q0 1.4-1.4 1.4h-4.2Q14 10 14 8.6V4.4q0-1.4 1.4-1.4zM4.4 14h4.2q1.4 0 1.4 1.4v4.2q0 1.4-1.4 1.4H4.4Q3 21 3 19.6v-4.2Q3 14 4.4 14zM15.4 14h4.2q1.4 0 1.4 1.4v4.2q0 1.4-1.4 1.4h-4.2q-1.4 0-1.4-1.4v-4.2q0-1.4 1.4-1.4z',
  club: 'm19.5 2-7.4 16.9Q11.4 21 9 21H4.7Q2 21 2.7 18.5l.7-2q.7-1.8 3-1.1l6.2 2M17 7.8l2.5-5.8M18.8 18.15a1.65 1.65 0 1 0 .01 0',
  history: 'M3 5v5h5M3.5 10a9 9 0 1 1 1.1 7M12 7v5l3.4 2.2',
  sun: 'M12 7.6a4.4 4.4 0 1 0 .01 0M12 1v3m0 16v3M1 12h3m16 0h3M4.2 4.2l2.2 2.2m11.2 11.2 2.2 2.2M4.2 19.8l2.2-2.2M17.6 6.4l2.2-2.2',
  gear: 'm9.4 4 .6-2h4l.6 2 2.2 1.2 2.2-.4 2 3.5-1.5 1.8v3.8l1.5 1.8-2 3.5-2.2-.4-2.2 1.2-.6 2h-4l-.6-2-2.2-1.2-2.2.4-2-3.5 1.5-1.8v-3.8L3 8.3l2-3.5 2.2.4zM12 8.65a3.35 3.35 0 1 0 .01 0',
  down: 'm5 9 7 7 7-7', up: 'm5 15 7-7 7 7', left: 'm15 5-7 7 7 7', right: 'm9 5 7 7-7 7', check: 'm4 12 5 5L20 6',
  close: 'm5 5 14 14M5 19 19 5', edit: 'm3 21 1-5L17 3q1-1 2 0l2 2q1 1 0 2L8 20zM15 5l4 4',
  bin: 'M4 6h16M9 6V3.5h6V6M6 6l1 15h10l1-15M10 10v7M14 10v7', aim: 'M12 3v18M3 12h18M12 5.5a6.5 6.5 0 1 0 .01 0',
}
export const Icon = ({ name }: { name: string }) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={paths[name]} />
  </svg>
)

/** The face seen from the front, with the hit on it. No dot if the spot wasn't read. */
export function Face({ shot, club }: { shot: Shot | undefined; club?: string }) {
  const id = useId().replace(/\W/g, '')
  const side = valueOf(shot, 'offset'), up = valueOf(shot, 'height')
  const h = headOf(shot?.club ?? club)
  const [cx, cy] = h.middle, [left, top, right, bottom] = h.cross, t = 1.3 * h.mm
  const error = Math.max(Number(shot?.impact_side_mm_error ?? 0), Number(shot?.impact_height_mm_error ?? 0))
  const x = cx - (side ?? 0) * h.mm, y = cy - (up ?? 0) * h.mm, dot = h.box[2] * 0.02
  let ticks = '' // 5 mm apart
  for (let i = -30; i <= 30; i++) {
    const tx = cx + i * 5 * h.mm, ty = cy + i * 5 * h.mm
    if (i && tx > left && tx < right) ticks += `M${tx} ${cy - t}V${cy + t}`
    if (i && ty > top && ty < bottom) ticks += `M${cx - t} ${ty}H${cx + t}`
  }
  return (
    <svg className="head" viewBox={h.box.join(' ')} aria-hidden="true" style={shot?.hand === 'left' ? { transform: 'scaleX(-1)' } : undefined}>
      <defs>
        <linearGradient id={`${id}g`} gradientUnits="userSpaceOnUse" x1="0" x2="0" y1={h.fade[0]} y2={h.fade[1]}><stop stopColor="#000" /><stop offset="1" stopColor="#fff" /></linearGradient>
        <mask id={`${id}m`} maskUnits="userSpaceOnUse" x={h.box[0]} y={h.box[1]} width={h.box[2]} height={h.box[3]}><rect x={h.box[0]} y={h.box[1]} width={h.box[2]} height={h.box[3]} fill={`url(#${id}g)`} /></mask>
      </defs>
      <path className="edge" d={h.edge} mask={`url(#${id}m)`} />
      <path className="fine" d={h.face + h.lines} />
      <path className="cross" d={`M${left} ${cy}H${right}M${cx} ${top}V${bottom}${ticks}`} />
      {hasHit(shot) && <>
        {error > 0 && <circle className="unsure" cx={x} cy={y} r={dot + error * h.mm} />}
        <circle className="hit" cx={x} cy={y} r={dot} />
      </>}
    </svg>
  )
}

export function Flight({ shot }: { shot: Shot | undefined }) {
  const id = useId().replace(/\W/g, '')
  const total = valueOf(shot, 'total'), carry = valueOf(shot, 'carry'), apex = valueOf(shot, 'apex')
  if (total === null || carry === null || apex === null) return <span className="value">–</span>
  const end = 354 - (320 * (total - carry)) / total, top = 180 - apex * 0.99
  const arc = `M34 180 C${end * 0.45} ${top * 0.1} ${end * 0.81} ${top - 60} ${end} 180`
  return (
    <svg viewBox="0 0 390 220" aria-hidden="true">
      <defs><linearGradient id={id} x1="0" y1="0" x2="0" y2="1"><stop stopColor="#bafa53" stopOpacity=".28" /><stop offset="1" stopColor="#bafa53" stopOpacity="0" /></linearGradient></defs>
      <g fill="none" stroke="#495056" strokeWidth=".8" strokeDasharray="3 4">
        {[1, 2, 3, 4].map((i) => <path key={i} d={`M${34 + i * 80} 28V180M34 ${180 - i * 36}H354`} />)}
      </g>
      <path d="M34 180H354" stroke="#8e979c" />
      <path d={`${arc}Z`} fill={`url(#${id})`} /><path d={arc} stroke="#bcfb54" fill="none" strokeWidth="3.5" />
      <path d={`M${end} 180 Q${(end + 354) / 2} 167 354 180`} fill="none" stroke="#bcfb54" strokeWidth="2" strokeDasharray="3 2" />
      <circle cx="34" cy="180" r="4" fill="white" /><circle cx={end} cy="180" r="5" fill="#bcfb54" />
      <g fontSize="13" fontWeight="500" fill="#c6ced4" textAnchor="middle">
        <text x="34" y="202">0</text><text x="194" y="202">{Math.round(total / 2)}</text><text x="350" y="202">{Math.round(total)} yd</text>
        <text x="202" y={(top - 60) * 0.36 + 39} fill="#f9fafb" fontSize="16" fontWeight="650">{Math.round(apex)} ft</text>
      </g>
    </svg>
  )
}

export function Mini({ metric, value, kind, hand }: { metric: string; value: number; kind: string; hand: 'right' | 'left' }) {
  if (kind === 'side') {
    const cx = 110 + Math.max(-80, Math.min(80, value * (metric === 'offline' ? 3 : metric === 'sideSpin' ? 0.04 : 9)))
    return (
      <svg className="mini" viewBox="0 0 220 56" aria-hidden="true">
        <path d="M25 16H195" stroke="#69737c" strokeWidth="2" />
        {Array.from({ length: 17 }, (_, i) => <path key={i} d={`M${30 + 10 * i} 9v${i % 4 ? 5 : 12}`} stroke={i === 8 ? '#fff' : '#858e95'} strokeWidth="1.4" />)}
        <path d={`M110 16 H${cx}`} stroke="#bafa53" strokeWidth="3" /><circle cx={cx} cy="16" r="5" fill="#bafa53" stroke="#1b1d20" strokeWidth="1.5" />
        <text x="110" y="47" fontSize="15.5" letterSpacing="1.3" fontWeight="600" fill="#c5cbd0" textAnchor="middle">{word(metric, value, hand).toUpperCase()}</text>
      </svg>
    )
  }
  const down = kind === 'descent'
  const angle = Math.min(60, Math.max(-20, value)), r = (angle * Math.PI) / 180
  const long = Math.min(141, Math.abs(43 / Math.sin(r || 0.001)))
  return (
    <svg className="mini" viewBox="0 0 220 60" aria-hidden="true">
      <g transform={`translate(${down ? 177 : 44},${angle < 0 ? 12 : 49})`}>
        <path d={`M${down ? -157 : -18} 0 H${down ? 18 : 157}`} stroke="#868f97" strokeWidth="2" strokeLinecap="round" />
        <g transform={`scale(${down ? -1 : 1} 1)`}>
          <path d={`M0 0H${long * Math.cos(r)}V${-long * Math.sin(r)}Z`} fill="#bafa5329" />
          <path d={`M0 0L${long * Math.cos(r)} ${-long * Math.sin(r)}`} stroke="#bafa53" strokeWidth="3" strokeLinecap="round" />
        </g>
        <circle r="5.8" fill="white" />
      </g>
    </svg>
  )
}
