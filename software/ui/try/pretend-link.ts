// Stands in for socket.io-client and the unit behind it, inside the page. It sends what foss-server sends, in the
// same order. Its shots were made by foss-server itself (`data.json`, from `tools/try_page.py`).
import type { Body, Distances, Settings, Shot, Status } from '../src/unit'
import made from './data.json'

type Made = {
  clubs: Record<string, { states: Record<string, string>; shots: Record<string, unknown>[] }>
  settings: Settings; distances: Distances; ball: [number, number]
  cameras: { f: number; c: [number, number]; rotation: number[][]; position: number[]; picture: string }[]
}
const data = made as unknown as Made
export const pictures = data.cameras.map((c) => c.picture)

const PUTTER = 'putter', BALL_R = 0.021335
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms))

const listeners: Record<string, ((d: never) => void)[]> = {}
const changed = new Set<() => void>()
export const onChange = (f: () => void) => changed.add(f)
function send(event: string, d: unknown = {}) {
  // A copy, as if it had come over the network.
  for (const f of listeners[event] ?? []) f(structuredClone(d) as never)
  changed.forEach((f) => f())
}

const settings: Settings = { ...data.settings, club: '7-iron', ball_type: 'rct', ball_dots: true, aligned: true }
let distances = data.distances
let shots: Shot[] = []
let deleted: Shot[] = []
let status: Status = { state: 'ready', reason: null, can_shoot: true, cameras: 2, tilt_deg: 10, battery_pct: 82 }
let lastClub = '7-iron'
const next: Record<string, number> = {}

export const canHit = () => status.state === 'ready'
export const isPutting = () => settings.club === PUTTER
const setStatus = (state: string, reason: string | null = null) => send('unit_status', (status = { ...status, state, reason, can_shoot: state === 'ready' }))
const states = () => send('number_states', data.clubs[settings.club]!.states)
const session = () => send('session_state', { mock_mode: true, club: settings.club, shots })

function setClub(club: string) {
  if (!data.clubs[club]) return
  if (club !== PUTTER) lastClub = club
  settings.club = club
  send('club_changed', { club, selected: true })
  states()
}
export const switchPutting = () => setClub(isPutting() ? lastClub : PUTTER)

// Shots

/** As in `solve/putt_distance.py`: it slides, then rolls. */
function rolls(mph: number, green: number) {
  const v = mph * 0.44704, slows = 1.83 ** 2 / (2 * green * 0.3048)
  return Math.round(((v * v * (1 - 0.73 ** 2)) / 6 + (0.73 * v) ** 2 / (2 * slows)) / 0.3048 * 10) / 10
}
const withRoll = (s: Shot): Shot => s.club === PUTTER && typeof s.ball_speed_mph === 'number'
  ? { ...s, putt_distance_ft: rolls(s.ball_speed_mph, s.green_speed_ft ?? 10) } : s

function make(at = Date.now()): Shot {
  const { club, location, ball_type, ball_dots, hand, green_speed_ft } = settings
  const mine = data.clubs[club]!.shots, n = next[club] ?? 0
  next[club] = (n + 1) % mine.length
  const shot = { ...mine[n], club, location, ball_type, ball_dots, hand, green_speed_ft: club === PUTTER ? green_speed_ft : null }
  return withRoll({ ...shot, timestamp: new Date(at).toISOString(), shot_uid: `pretend-${at}` } as Shot)
}
/** What's known at each moment: the radar's speeds come first, then its angles, then what the cameras saw. */
const ABOUT = ['club', 'location', 'ball_type', 'ball_dots', 'hand', 'green_speed_ft', 'timestamp', 'shot_uid', 'practice_swing', 'not_level']
const FIRST = [...ABOUT, 'ball_speed_mph', 'club_speed_mph', 'smash_factor']
const SECOND = [...FIRST, 'launch_angle_vertical', 'launch_angle_horizontal', 'spin_rpm', 'carry_spin_adjusted', 'total_yards', 'side_yards', 'peak_height_ft', 'landing_angle_deg']
const part = (s: Shot, fields: string[]) => Object.fromEntries(Object.entries(s).filter(([k]) => fields.includes(k.replace(/_kind$/, '')))) as Shot

let busy = false, run = 0
export async function hit(miss: boolean) {
  if (busy || !canHit()) return
  busy = true
  const mine = run, off = () => mine !== run // turned on again meanwhile
  try {
    send('shot_processing', { state: 'capturing' })
    await wait(isPutting() ? 1200 : 600)
    if (off()) return
    if (miss) return send('shot_processing', { state: 'failed' })
    const shot = make()
    shots = [...shots, shot]
    if (shot.club === PUTTER) return send('shot', { shot })
    send('shot', { shot: part(shot, FIRST) })
    await wait(700)
    if (!off()) send('shot_update', { shot: part(shot, SECOND) })
    await wait(500)
    if (!off() && shots.some((s) => s.timestamp === shot.timestamp)) send('shot_update', { shot: shots.find((s) => s.timestamp === shot.timestamp) })
  } finally {
    if (!off()) busy = false
  }
}

// Starting, leveling and packing

const body = (b: Body) => send('body', b)
async function level(mine: number) {
  const from: [number, number] = [2.6, 7.1]
  for (let s = settings.level_wait_s; s > 0; s--) {
    body({ state: 'hold_still', roll_deg: from[0], tilt_deg: from[1], seconds_left: s, feet_moving: false })
    setStatus('hold_still')
    await wait(1000)
    if (mine !== run) return
  }
  for (let i = 0; i <= 24; i++) {
    const left = (1 - i / 24) ** 1.6
    body({ state: 'leveling', roll_deg: from[0] * left, tilt_deg: 10 - (10 - from[1]) * left, feet_moving: i < 24 })
    setStatus('leveling')
    await wait(130)
    if (mine !== run) return
  }
  body({ state: 'level', roll_deg: 0, tilt_deg: 10, feet_moving: false })
  busy = false
  setStatus(settings.aligned ? 'ready' : 'aligning')
}
export async function turnOn() {
  const mine = ++run
  busy = true
  settings.aligned = false
  send('unit_settings', settings)
  send('shot_processing', { state: 'failed' })
  body({})
  setStatus('starting', 'radar')
  await wait(1500)
  if (mine === run) await level(mine)
}
async function order(what: string) {
  const mine = ++run
  busy = true
  const packing = what === 'pack_up'
  if (what !== 'level') {
    body({ state: 'not_ready', reason: packing ? 'feet_up' : 'feet_down', roll_deg: 0.4, tilt_deg: 10, feet_moving: true })
    setStatus('not_ready', packing ? 'feet_up' : 'feet_down')
    await wait(3000)
    if (mine !== run) return
  }
  if (packing) return setStatus('not_ready', 'safe_to_turn_off')
  await level(mine)
}

// The alignment page, with the same geometry as `calibration/target_line.py`

const [ballX, ballY] = data.ball
const rad = (deg: number) => (deg * Math.PI) / 180
type Camera = Made['cameras'][number]
function project(c: Camera, p: number[]): [number, number] {
  const d = p.map((v, i) => v - c.position[i]!)
  const [x, y, z] = c.rotation.map((row) => row.reduce((sum, v, i) => sum + v * d[i]!, 0)) as [number, number, number]
  return [c.c[0] + (c.f * x) / z, c.c[1] + (c.f * y) / z]
}
function alignment() {
  const a = rad(settings.target_line_deg), cos = Math.cos(a), sin = Math.sin(a)
  const along = Array.from({ length: 24 }, (_, i) => -0.35 + (1.55 * i) / 23)
  const corners = [[-0.1, -0.1], [0.1, -0.1], [0.1, 0.1], [-0.1, 0.1]] as const
  return {
    ok: true, target_line_deg: settings.target_line_deg, place: 'in_zone', light_ok: true, calibrated: true,
    cameras: data.cameras.map((c) => ({
      size: [640, 400],
      line: along.map((s) => project(c, [ballX + s * cos, ballY + s * sin, -BALL_R])),
      zone: corners.map(([x, y]) => project(c, [x * cos - y * sin, x * sin + y * cos, -BALL_R])),
      ball: project(c, [ballX, ballY, 0]),
      ball_px: (c.f * BALL_R) / Math.hypot(ballX - c.position[0]!, ballY - c.position[1]!, c.position[2]!),
    })),
  }
}
function dragLine(camera: number, px: number, py: number) {
  const c = data.cameras[camera]
  if (!c) return
  const seen = [(px - c.c[0]) / c.f, (py - c.c[1]) / c.f, 1]
  const d = [0, 1, 2].map((i) => seen.reduce((sum, v, row) => sum + v * c.rotation[row]![i]!, 0)) as [number, number, number]
  const s = d[2] < -1e-3 ? (-BALL_R - c.position[2]!) / d[2] : 200
  const x = c.position[0]! + s * d[0] - ballX, y = c.position[1]! + s * d[1] - ballY
  if (x < 0.1) return
  settings.target_line_deg = Math.max(-10, Math.min(10, Math.round((Math.atan2(y, x) * 1800) / Math.PI) / 10))
  send('unit_settings', settings)
}

// What the screen asks for

const newest = (a: Shot, b: Shot) => (a.timestamp < b.timestamp ? 1 : -1)
type Asked = { timestamp: string; club: string; do: string; camera: number; x: number; y: number; fail?: boolean }
function answer(event: string, d: Asked): object {
  const at = d.timestamp
  switch (event) {
    case 'set_club': setClub(d.club); break
    case 'set_tags':
      Object.assign(settings, d)
      send('tags_changed', d)
      break
    case 'set_shot_tags':
      shots = shots.map((s) => (s.timestamp === at ? withRoll({ ...s, ...(d as object) }) : s))
      send('shot_update', { shot: shots.find((s) => s.timestamp === at) })
      break
    case 'change_settings':
      Object.assign(settings, d)
      send('unit_settings', settings)
      if (settings.aligned && status.state === 'aligning') setStatus('ready')
      break
    case 'change_distances': send('distances', (distances = { ...distances, ...(d as object) })); break
    case 'get_history': return { ok: true, shots: [...shots].sort(newest), deleted: [...deleted].sort(newest) }
    case 'delete_shot':
      deleted.push(...shots.filter((s) => s.timestamp === at))
      shots = shots.filter((s) => s.timestamp !== at)
      send('shot_deleted', { timestamp: at })
      session()
      break
    case 'restore_shot':
      shots = [...shots, ...deleted.filter((s) => s.timestamp === at)].sort((a, b) => -newest(a, b))
      deleted = deleted.filter((s) => s.timestamp !== at)
      send('shot_restored', { timestamp: at })
      session()
      break
    case 'body': void order(d.do); break
    case 'get_alignment': return alignment()
    case 'drag_line': dragLine(d.camera, d.x, d.y); break
    case 'simulate_shot': void hit(d.fail === true); break
  }
  return { ok: true }
}

/** A few shots to start with, so there's something to look at. */
function before() {
  const ago = (minutes: number) => Date.now() - minutes * 60_000
  const some: [string, number][] = [['driver', 2], ['putter', 3], ['7-iron', 4]]
  let minutes = 12
  for (const [club, count] of some) {
    settings.club = club
    for (let i = 0; i < count; i++) shots.push(make(ago(minutes--)))
  }
}

/** What the unit's screen takes for its link to the unit. */
export function io(_: object) {
  setTimeout(() => {
    before()
    send('connect')
    send('unit_settings', settings)
    send('distances', distances)
    send('pages', null)
    states()
    session()
    body({ state: 'level', roll_deg: 0, tilt_deg: 10 })
    setStatus('ready')
  })
  return {
    on: (event: string, f: (d: never) => void) => void (listeners[event] ??= []).push(f),
    timeout: (_ms: number) => ({
      emitWithAck: async (event: string, d: object) => {
        await wait(15)
        return structuredClone(answer(event, structuredClone(d) as Asked)) as { ok: boolean }
      },
    }),
  }
}
