import type { Shot, Unit } from './unit'

/** `side` and `up` have a + or a −, as on a TrackMan: + is right, or up. */
export type Kind = 'side' | 'up' | 'offset' | 'height' | 'impact' | 'flight' | ''
/** `needs`: its fields. A tile is offered only while every one of them may be shown. */
export type Metric = { name: string; unit: string; places: number; kind: Kind; needs: string[] }
const m = (name: string, unit: string, places: number, kind: Kind, ...needs: string[]): Metric => ({ name, unit, places, kind, needs })

export const groups: Record<string, Record<string, Metric>> = {
  Ball: {
    ball: m('Ball speed', 'mph', 1, '', 'ball_speed_mph'),
    launch: m('Launch angle', '°', 1, '', 'launch_angle_vertical'),
    direction: m('Launch direction', '°', 1, 'side', 'launch_angle_horizontal'),
    spin: m('Spin rate', 'rpm', 0, '', 'spin_rpm'),
    axis: m('Spin axis', '°', 1, 'side', 'spin_axis_deg'),
    backspin: m('Backspin', 'rpm', 0, '', 'spin_rpm', 'spin_axis_deg'),
    sideSpin: m('Side spin', 'rpm', 0, 'side', 'spin_rpm', 'spin_axis_deg'),
  },
  Club: {
    club: m('Club speed', 'mph', 1, '', 'club_speed_mph'),
    smash: m('Smash factor', '', 2, '', 'smash_factor'),
    path: m('Club path', '°', 1, 'side', 'club_path_deg'),
    attack: m('Attack angle', '°', 1, 'up', 'club_angle_deg'),
    face: m('Face angle', '°', 1, 'side', 'face_angle_deg'),
    ftp: m('Face to path', '°', 1, 'side', 'face_to_path_deg'),
    loft: m('Dynamic loft', '°', 1, '', 'dynamic_loft_deg'),
    spinLoft: m('Spin loft', '°', 1, '', 'spin_loft_deg'),
    plane: m('Swing plane', '°', 1, '', 'swing_plane_deg'),
    swing: m('Swing direction', '°', 1, 'side', 'swing_direction_deg'),
    low: m('Low point', 'in', 1, '', 'low_point_in'),
  },
  Impact: {
    impact: m('Impact location', '', 0, 'impact', 'impact_side_mm', 'impact_height_mm'),
    offset: m('Offset', 'mm', 1, 'offset', 'impact_side_mm'),
    height: m('Height', 'mm', 1, 'height', 'impact_height_mm'),
  },
  Flight: {
    flight: m('Ball flight', '', 0, 'flight', 'total_yards', 'peak_height_ft'),
    carry: m('Carry', 'yds', 0, '', 'carry_spin_adjusted'),
    total: m('Total distance', 'yds', 0, '', 'total_yards'),
    offline: m('Offline', 'yds', 1, 'side', 'side_yards'),
    apex: m('Apex', 'ft', 0, '', 'peak_height_ft'),
    descent: m('Descent angle', '°', 1, '', 'landing_angle_deg'),
  },
  Putting: {
    roll: m('Roll distance', 'ft', 1, '', 'putt_distance_ft'),
  },
}
export const metrics: Record<string, Metric> = Object.assign({}, ...Object.values(groups))

export const basePages = [
  { name: 'Overview', count: 6, tiles: 'carry ball launch path impact spin club smash'.split(' ') },
  { name: 'Club data', count: 6, tiles: 'path face smash loft attack impact ftp plane'.split(' ') },
  { name: 'Impact', count: 3, tiles: 'impact offset height face path club ball smash'.split(' ') },
  { name: 'Ball flight', count: 3, tiles: 'flight carry total apex descent launch spin offline'.split(' ') },
  { name: 'Putting', count: 6, tiles: 'roll ball direction path impact club smash attack'.split(' ') },
]
const PUTTING = basePages.length - 1, IMPACT = 2
/** The putter is picked. Then there's a page for putts, and the ones for full swings are gone. */
export const putting = (u: Unit) => u.settings?.club === 'putter'
export const layouts = [1, 2, 3, 4, 6, 8]

/** On a putt the cameras say how far toward the heel or toe, and not how high. */
const needs = (u: Unit, key: string) => (key === 'impact' && putting(u) ? metrics.offset! : metrics[key])?.needs
const passed = (u: Unit, key: string) => needs(u, key)?.every((f) => u.states[f] === 'shown') ?? false
/** The club face is a picture as well as a number, so it's always there and says when the hit wasn't measured.
 *  Not on the Putting page, which says why it's empty until a number has passed. */
export const allowed = (u: Unit, key: string, page?: number) => (key === 'impact' && page !== PUTTING) || passed(u, key)
export const hasHit = (s: Shot | undefined) => valueOf(s, 'offset') !== null

/** What a page really shows. A tile that may not be shown leaves its place to the next one that may. */
export function tilesOf(u: Unit, page: number): string[] {
  const base = basePages[page]!
  const saved = u.pages?.pages[page]
  const count = saved?.count ?? base.count
  const wanted = (saved?.tiles ?? base.tiles).filter((k) => allowed(u, k, page))
  return wanted.slice(0, count)
}
/** A page is there once something on it, other than speeds and smash, may be shown. Impact always is, for its picture. */
function pageThere(u: Unit, page: number): boolean {
  if (page === 0) return true
  const common = ['ball', 'club', 'smash', 'carry']
  const { name, tiles } = basePages[page]!
  return name === 'Impact' || tiles.some((k) => !common.includes(k) && passed(u, k))
}
export const pagesThere = (u: Unit) => (putting(u) ? [PUTTING, IMPACT] : basePages.map((_, i) => i).filter((i) => i !== PUTTING && pageThere(u, i)))
/** The page on the screen. Picking the putter goes to its page, and picking another club goes back. */
export function pageNow(u: Unit): number {
  const there = pagesThere(u), wanted = putting(u) ? u.puttPage : u.pages?.page
  return wanted != null && there.includes(wanted) ? wanted : there[0]!
}

const field = (s: Shot | undefined, name: string) => (typeof s?.[name] === 'number' ? (s[name] as number) : null)
export function valueOf(s: Shot | undefined, key: string): number | null {
  if (key === 'backspin' || key === 'sideSpin') {
    const spin = field(s, 'spin_rpm'), axis = field(s, 'spin_axis_deg')
    if (spin === null || axis === null) return null
    const a = (axis * Math.PI) / 180
    return key === 'backspin' ? spin * Math.cos(a) : spin * Math.sin(a)
  }
  return field(s, metrics[key]!.needs[0]!)
}
export const estimated = (s: Shot | undefined, key: string) =>
  metrics[key]!.needs.some((f) => s?.[`${f}_kind`] === 'estimated')

export function text(s: Shot | undefined, key: string): string {
  const { places, kind } = metrics[key]!
  let n = valueOf(s, key)
  if (n === null) return '–'
  if (kind === 'offset' || kind === 'height') n = Math.abs(n) // its word says which way
  const signDisplay = kind === 'side' || kind === 'up' ? 'exceptZero' : 'auto'
  return n.toLocaleString('en-US', { minimumFractionDigits: places, maximumFractionDigits: places, signDisplay }).replace('-', '−')
}
/** What's under the picture of the face: nothing when the dot says it all, or before a shot. */
export function hitText(s: Shot | undefined): string {
  if (!s) return ''
  if (!hasHit(s)) return 'Not measured'
  if (valueOf(s, 'height') !== null) return ''
  const side = word('offset', valueOf(s, 'offset'), s?.hand ?? 'right')
  return side === 'Center' ? side : `${text(s, 'offset')} mm ${side.toLowerCase()}`
}
export function word(key: string, v: number | null, hand: 'right' | 'left'): string {
  if (v === null) return ''
  if (Math.abs(v) < 0.05) return 'Center'
  const forHand = hand === 'right' ? v : -v
  if (key === 'offset') return v > 0 ? 'Toe' : 'Heel'
  if (key === 'height') return v > 0 ? 'High' : 'Low'
  if (key === 'path') return forHand > 0 ? 'In to out' : 'Out to in'
  if (key === 'face' || key === 'ftp') return forHand > 0 ? 'Open' : 'Closed'
  return v > 0 ? 'Right' : 'Left'
}

export const clubs: [string, string][] = [
  ['driver', 'Driver'], ['3-wood', '3 Wood'], ['5-wood', '5 Wood'], ['7-wood', '7 Wood'], ['3-hybrid', '3 Hybrid'],
  ['5-hybrid', '5 Hybrid'], ['7-hybrid', '7 Hybrid'], ['9-hybrid', '9 Hybrid'], ['2-iron', '2 Iron'], ['3-iron', '3 Iron'],
  ['4-iron', '4 Iron'], ['5-iron', '5 Iron'], ['6-iron', '6 Iron'], ['7-iron', '7 Iron'], ['8-iron', '8 Iron'],
  ['9-iron', '9 Iron'], ['pw', 'Pitching wedge'], ['gw', 'Gap wedge'], ['sw', 'Sand wedge'], ['lw', 'Lob wedge'],
  ['putter', 'Putter'],
]
export const clubName = (id: string | undefined) => clubs.find(([k]) => k === id)?.[1] ?? 'No club'

// Status in plain words
const reasons: Record<string, string> = {
  radar: 'Radar starting', radar_lost: 'Radar not answering', radar_busy: 'Radar getting ready', closer: 'Move the ball closer',
  farther: 'Move the ball farther back', too_uneven: 'Too uneven, move the unit', hold_up: 'Hold the unit up',
  feet_down: 'Feet moving, hold the unit up', finding_switch: 'Feet moving, hold the unit up',
  feet_up: 'Feet folding, keep the power on', packed: 'Packed, open the rear leg to start', foot_stuck: 'A foot is stuck, hold the unit up',
  foot_wont_fold: 'A foot didn’t fold, hold the unit up', foot_too_long: 'A foot ran too long, hold the unit up',
  cant_level: 'Can’t get level, lift it and set it down again', tilt_sensor: 'Tilt sensor not answering',
  putting_needs_cameras: 'Putting needs the cameras', low_light: 'Too dark for the cameras',
  battery_empty: 'Battery empty, turning off', safe_to_turn_off: 'Safe to press the red button',
}
const statesText: Record<string, string> = {
  starting: 'Starting', hold_still: 'Hold still', leveling: 'Leveling', aligning: 'Check the target line',
  place_ball: 'Place a ball', move_ball: 'Move the ball', ready: 'Ready', reading: 'Reading shot', not_ready: 'Not ready',
}
export function statusText(u: Unit): string {
  if (!u.connected) return 'Connecting'
  if (!u.status) return 'Starting'
  const { state, reason } = u.status
  if (state === 'ready') return reason === 'low_light' ? 'Ready · Low light, radar only' : reason === 'one_camera' ? 'Ready · One camera' : reason === 'radar_only' ? 'Ready · Radar only' : reason === 'storage_low' ? 'Ready · Storage low' : reason === 'storage_full' ? 'Ready · Storage full' : 'Ready'
  return (reason && reasons[reason]) || statesText[state] || state
}
