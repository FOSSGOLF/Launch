// The drawings inside tiles. The shapes are from the owner's design.
import { useId } from 'react'
import { valueOf, word } from './metrics'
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

const ironShape = 'M35 29 Q51 16 85 24 Q139 34 190 69 Q208 82 216 79 Q224 76 227 65 L240 19 L260 25 L244 93 Q241 110 221 123 Q206 133 178 135 L55 135 Q29 135 22 110 Q7 54 35 29Z'
const ironFace = 'M43 33 Q59 25 91 34 Q137 43 184 76 L184 126 H45 Q27 116 25 77 Q25 46 43 33Z'
const woodShape = 'M22 92 Q14 40 96 24 Q176 16 214 58 L232 18 L250 24 L232 82 Q228 124 176 134 Q104 144 52 132 Q26 122 22 92Z'
const woodFace = 'M40 90 Q34 52 100 40 Q168 34 198 66 Q206 102 170 116 Q104 126 62 116 Q42 108 40 90Z'

/** The face seen from the front, with the hit on it. No mark if the spot wasn't read. */
export function Face({ shot, club }: { shot: Shot | undefined; club?: string }) {
  const id = useId().replace(/\W/g, '')
  const side = valueOf(shot, 'offset'), up = valueOf(shot, 'height')
  const wood = /driver|wood|hybrid/.test(shot?.club ?? club ?? '')
  const shape = wood ? woodShape : ironShape, face = wood ? woodFace : ironFace
  const [cx, cy] = wood ? [120, 80] : [112, 86]
  const error = Math.max(Number(shot?.impact_side_mm_error ?? 0), Number(shot?.impact_height_mm_error ?? 0))
  const x = cx! - (side ?? 0) * 2.15, y = cy! - (up ?? 0) * 2.15
  return (
    <svg viewBox="0 0 280 155" aria-hidden="true" style={shot?.hand === 'left' ? { transform: 'scaleX(-1)' } : undefined}>
      <defs>
        <linearGradient id={`${id}m`} x1="0" y1=".2" x2="1" y2=".4">
          {[[0, '#656e75'], [0.12, '#eff2f1'], [0.26, '#929a9d'], [0.52, '#555b60'], [0.71, '#ced4d5'], [0.8, '#575d60'], [0.88, '#f9fcfd'], [1, '#777f86']].map(([o, c]) => <stop key={o} offset={o} stopColor={String(c)} />)}
        </linearGradient>
        <linearGradient id={`${id}f`} x1=".1" y1="0" x2=".7" y2="1">
          {[[0, '#a6aeb4'], [0.42, '#59636b'], [0.73, '#79828a'], [1, '#b4bbc1']].map(([o, c]) => <stop key={o} offset={o} stopColor={String(c)} />)}
        </linearGradient>
        <radialGradient id={`${id}h`}>
          <stop stopColor="#fff" /><stop offset=".13" stopColor="#fff9ac" /><stop offset=".24" stopColor="#fe3920" /><stop offset=".4" stopColor="#ff8d04" />
          <stop offset=".56" stopColor="#e7f52d" /><stop offset=".72" stopColor="#77fa39" stopOpacity=".78" /><stop offset="1" stopColor="#2dd894" stopOpacity="0" />
        </radialGradient>
        <clipPath id={`${id}c`}><path d={face} /></clipPath>
      </defs>
      <path d={shape} transform="translate(0,4)" fill="#40464c" stroke="#777f84" />
      <path d={shape} fill={`url(#${id}m)`} stroke="#bbc2c5" strokeWidth="1.4" />
      <g clipPath={`url(#${id}c)`}>
        <path fill={`url(#${id}f)`} d="M0 0H210V140H0z" />
        {Array.from({ length: 16 }, (_, i) => <path key={i} d={`M39 ${35 + i * 6}H${wood ? 200 : 179}`} stroke="#39434d" strokeWidth="1.55" />)}
      </g>
      <path d={`M${cx} 18V145M10 ${cy}H215`} stroke="white" strokeWidth="1.4" opacity=".85" strokeDasharray="5 3" />
      {side !== null && up !== null && <>
        {error > 0 && <circle cx={x} cy={y} r={22 + error * 2.15} fill="#ffffff1c" stroke="#ffffff66" strokeDasharray="3 3" />}
        <circle className="hit" cx={x} cy={y} r="22" fill={`url(#${id}h)`} />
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
