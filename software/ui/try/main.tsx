// The page around the unit's screen: its size, and the buttons that stand in for hitting a ball.
import { createRoot } from 'react-dom/client'
import { App } from '../src/App'
import '../src/style.css'
import './style.css'
import { canHit, hit, isPutting, onChange, pictures, switchPutting, turnOn } from './pretend-link'

const el = <T extends HTMLElement>(id: string) => document.getElementById(id) as T
const unit = el('unit')

// The screen fills its window. Here its window is the unit on this page.
Object.defineProperty(window, 'innerWidth', { configurable: true, get: () => unit.clientWidth })
Object.defineProperty(window, 'innerHeight', { configurable: true, get: () => unit.clientHeight })
new ResizeObserver(() => dispatchEvent(new Event('resize'))).observe(unit)
Object.assign(window, { pretendPictures: pictures })

el('hit').onclick = () => void hit(false)
el('miss').onclick = () => void hit(true)
el('putt').onclick = switchPutting
el('start').onclick = () => void turnOn()
onChange(() => {
  const putt = isPutting()
  el<HTMLButtonElement>('hit').disabled = el<HTMLButtonElement>('miss').disabled = !canHit()
  el('hit').textContent = putt ? 'Hit a putt' : 'Hit a shot'
  el('putt').textContent = putt ? 'Back to full swings' : 'Switch to putting'
})
const full = el('full')
full.hidden = !document.fullscreenEnabled
full.onclick = () => void (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => (full.hidden = true))
document.addEventListener('fullscreenchange', () => (full.textContent = document.fullscreenElement ? 'Leave full screen' : 'Full screen'))

createRoot(el('root')).render(<App />)
