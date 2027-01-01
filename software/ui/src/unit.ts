// Everything the unit says, in one place. The screen only shows it: nothing is worked out here but
// back spin and side spin, which are the two parts of a spin that was read.
import { useSyncExternalStore } from 'react'
import { io } from 'socket.io-client'

export type Shot = {
  timestamp: string
  shot_uid: string
  club: string
  location: 'indoor' | 'outdoor'
  ball_type: 'rct' | 'normal'
  ball_dots: boolean
  hand: 'right' | 'left'
  not_level?: boolean
  practice_swing?: boolean
  green_speed_ft?: number | null
} & Record<string, unknown>

export type Status = {
  state: string
  reason: string | null
  can_shoot: boolean
  cameras: number
  tilt_deg: number | null
  battery_pct: number | null
}
export type Settings = {
  club: string
  location: 'indoor' | 'outdoor'
  ball_type: 'rct' | 'normal'
  ball_dots: boolean
  hand: 'right' | 'left'
  green_speed_ft: number
  target_line_deg: number
  level_wait_s: number
  brightness: number
  aligned: boolean
}
export type Body = {
  state?: string
  reason?: string | null
  tilt_deg?: number | null
  roll_deg?: number | null
  seconds_left?: number | null
  feet_moving?: boolean
}
export type Distances = { ball_m: number; net_m: number; antenna_depth_m: number; speed_radar_above_ball_m: number }
export type Page = { count: number; tiles: string[] }
export type Pages = { page: number; pages: Page[] }

export type Unit = {
  connected: boolean
  pretend: boolean
  shots: Shot[]
  /** The shot on the screen: the newest, unless an older one was picked. */
  picked: string | null
  working: boolean
  failed: number
  deleted: { timestamp: string; at: number } | null
  status: Status | null
  settings: Settings | null
  body: Body
  distances: Distances | null
  states: Record<string, 'off' | 'trial' | 'shown'>
  pages: Pages | null
  /** The page while the putter is picked. Not remembered. */
  puttPage: number | null
  pagesLoaded: boolean
}

let unit: Unit = {
  connected: false, pretend: false, shots: [], picked: null, working: false, failed: 0, deleted: null, status: null,
  settings: null, body: {}, distances: null, states: {}, pages: null, puttPage: null, pagesLoaded: false,
}
const heard = new Set<() => void>()
export function change(next: Partial<Unit>) {
  unit = { ...unit, ...next }
  heard.forEach((f) => f())
}
export const useUnit = () => useSyncExternalStore((f) => (heard.add(f), () => heard.delete(f)), () => unit)
export const now = () => unit

const socket = io({ transports: ['websocket'], reconnectionDelayMax: 2000 })
type Answer = { ok: boolean; error?: string } & Record<string, unknown>
export async function ask(event: string, data: object = {}): Promise<Answer> {
  try {
    return await socket.timeout(4000).emitWithAck(event, data)
  } catch {
    return { ok: false, error: 'The unit didn’t answer' }
  }
}

// For the tests, which have to ask for pretend shots.
Object.assign(window, { foss: ask })

function put(shot: Shot, fresh: boolean) {
  const at = unit.shots.findIndex((s) => s.timestamp === shot.timestamp)
  // Only a new shot is added. An update to one that isn't here is for a deleted or older shot.
  if (at < 0 && !fresh) return
  const shots = [...unit.shots]
  if (at >= 0) shots[at] = shot
  else {
    shots.push(shot)
    shots.sort((a, b) => (a.timestamp < b.timestamp ? -1 : 1))
  }
  change({ shots, ...(fresh && at < 0 ? { picked: null, working: false } : {}) })
}

socket.on('connect', () => change({ connected: true }))
socket.on('disconnect', () => change({ connected: false, working: false }))
socket.on('session_state', (d) => change({ shots: d.shots, pretend: d.mock_mode, picked: null }))
socket.on('shot', (d) => put(d.shot, true))
socket.on('shot_update', (d) => put(d.shot, false))
socket.on('shot_deleted', (d) => {
  const known = unit.shots.some((s) => s.timestamp === d.timestamp)
  change({
    shots: unit.shots.filter((s) => s.timestamp !== d.timestamp), picked: null,
    deleted: known ? { timestamp: d.timestamp, at: Date.now() } : unit.deleted,
  })
})
socket.on('shot_restored', () => change({ deleted: null }))
socket.on('shot_processing', (d) =>
  change(d.state === 'failed' ? { working: false, failed: Date.now() } : { working: true }))
// Nothing else says it's over when there was no shot, as after a practice stroke.
socket.on('unit_status', (status) => change({ status, ...(status.state === 'reading' ? {} : { working: false }) }))
socket.on('unit_settings', (settings) => change({ settings }))
socket.on('tags_changed', (t) => unit.settings && change({ settings: { ...unit.settings, ...t } }))
socket.on('club_changed', (d) => unit.settings && change({ settings: { ...unit.settings, club: d.club }, puttPage: null }))
socket.on('body', (body) => change({ body }))
socket.on('distances', (distances) => change({ distances }))
socket.on('number_states', (states) => change({ states }))
socket.on('pages', (pages) => change({ pages, pagesLoaded: true }))

export function savePages(pages: Pages) {
  change({ pages })
  void ask('save_pages', pages)
}
export const currentShot = (u: Unit) => u.shots.find((s) => s.timestamp === u.picked) ?? u.shots.at(-1)
export const shotNumber = (u: Unit, s: Shot) => u.shots.findIndex((x) => x.timestamp === s.timestamp) + 1
