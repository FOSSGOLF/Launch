import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Face, Flight, Mini } from './art'
import { estimated, hasHit, metrics, text, valueOf, word } from './metrics'
import { useUnit, type Shot } from './unit'

export const grid = (n: number) => ({ className: `tiles ${n === 3 ? 'mixed' : ''}`, style: { '--n': n === 3 ? 3 : n <= 2 ? n : Math.ceil(n / 2) } as object })

function Tile({ metric, shot, index }: { metric: string; shot: Shot | undefined; index: number }) {
  const { name, unit, kind } = metrics[metric]!
  const club = useUnit().settings?.club
  const v = valueOf(shot, metric), hand = shot?.hand ?? 'right'
  const graph = kind === 'impact' || kind === 'flight', small = ['side', 'launch', 'descent'].includes(kind) && v !== null
  const foot = ['offset', 'height'].includes(kind) && v !== null ? `${unit} · ${word(metric, v, hand)}` : unit === '°' ? '' : unit
  const guess = shot && estimated(shot, metric) && (graph || v !== null)
  const shown = text(shot, metric), missing = kind === 'impact' && !hasHit(shot) ? 'Not measured' : ''
  return (
    <button className={`tile ${graph ? 'graph' : small ? 'miniTile' : ''}`} data-index={index} data-metric={metric}
      aria-label={`${name} ${graph ? missing : shown} ${foot}${guess ? ' estimated' : ''}. Hold to change`}>
      <span className="label">{name}</span>
      {graph ? <div className="art">{kind === 'impact' ? <Face shot={shot} club={club} /> : <Flight shot={shot} />}</div> : <>
        <span className={`value ${v === null ? 'missed' : ''}`}>{shown}{unit === '°' && v !== null && <i>°</i>}</span>
        {small ? <Mini metric={metric} value={v} kind={kind} hand={hand} /> : <span className="unit">{foot}</span>}
      </>}
      {missing && <span className="noHit">{missing}</span>}
      {guess && <span className="guess">estimated</span>}
    </button>
  )
}

type Props = { tiles: string[]; shot: Shot | undefined; page: number; onSwipe: (d: number) => void; onTap: (i: number) => void; onHold: (i: number) => void }
/** Swipe up or down to change page, tap a tile for its last shots, hold it to change it. */
export function Tiles({ tiles, shot, page, onSwipe, onTap, onHold }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const start = useRef<{ x: number; y: number; index: number; timer: number; done: boolean } | null>(null)
  const [held, setHeld] = useState<number | null>(null)

  useLayoutEffect(() => {
    // Long numbers shrink until they fit their tile.
    for (const tile of box.current?.querySelectorAll<HTMLElement>('.tile') ?? [])
      for (const el of tile.querySelectorAll<HTMLElement>('.value,.label')) {
        el.style.fontSize = ''
        if (el.classList.contains('value')) el.style.fontSize = `${Math.min(tile.clientWidth * 0.32, tile.clientHeight * 0.405)}px`
        const range = document.createRange()
        range.selectNodeContents(el)
        const wide = range.getBoundingClientRect().width / (tile.getBoundingClientRect().width / tile.offsetWidth || 1)
        if (wide > tile.clientWidth * 0.9) el.style.fontSize = `${(parseFloat(getComputedStyle(el).fontSize) * tile.clientWidth * 0.9) / wide}px`
      }
  })
  useEffect(() => {
    // Moves: with only `touch-action: none`, Chromium drops the first tap after a swipe.
    // Lifting: otherwise the same finger also taps whatever just opened under it.
    const el = box.current!, stop = (e: TouchEvent) => e.preventDefault()
    el.addEventListener('touchmove', stop, { passive: false })
    el.addEventListener('touchend', stop, { passive: false })
    return () => {
      window.clearTimeout(start.current?.timer)
      el.removeEventListener('touchmove', stop)
      el.removeEventListener('touchend', stop)
    }
  }, [])

  const end = () => {
    window.clearTimeout(start.current?.timer)
    start.current = null
    setHeld(null)
  }
  const count = tiles.length === 5 ? 6 : tiles.length === 7 ? 8 : tiles.length
  return (
    <div id="window" ref={box}
      onContextMenu={(e) => e.preventDefault()}
      onPointerDown={(e) => {
        const tile = (e.target as HTMLElement).closest<HTMLElement>('.tile')
        if (!tile || !e.isPrimary || e.button !== 0) return
        const index = Number(tile.dataset.index)
        e.currentTarget.setPointerCapture(e.pointerId)
        setHeld(index)
        start.current = {
          x: e.clientX, y: e.clientY, index, done: false,
          timer: window.setTimeout(() => {
            end()
            onHold(index)
          }, 510),
        }
      }}
      onPointerMove={(e) => {
        const s = start.current
        if (s && Math.hypot(e.clientX - s.x, e.clientY - s.y) > 11) {
          window.clearTimeout(s.timer)
          s.done = true
          setHeld(null)
        }
      }}
      onPointerUp={(e) => {
        const s = start.current
        if (!s) return
        const dx = e.clientX - s.x, dy = e.clientY - s.y
        end()
        if (Math.abs(dy) > Math.max(32, Math.abs(dx) * 1.15)) onSwipe(dy < 0 ? 1 : -1)
        else if (!s.done) onTap(s.index)
      }}
      onPointerCancel={end}>
      <div id="tiles" key={page} {...grid(count)} data-count={count}>
        {tiles.map((k, i) => <Tile key={k} metric={k} shot={shot} index={i} />)}
      </div>
      {held !== null && <style>{`.tile[data-index="${held}"]:after{content:"";position:absolute;background:var(--accent);height:4px;bottom:0;left:0;animation:hold .5s linear forwards}`}</style>}
    </div>
  )
}
