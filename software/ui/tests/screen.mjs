// Uses the unit's screen by touch, as a person would. Run by tests/test_screen.py, which starts the
// server first: node screen.mjs <address> <what> [folder for pictures]
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'

const require = createRequire(import.meta.url)
const { chromium } = require(process.env.PLAYWRIGHT ?? 'playwright')
const [, , address, what, pictures] = process.argv

const browser = await chromium.launch()
const context = await browser.newContext({ viewport: { width: 1024, height: 600 }, hasTouch: true, deviceScaleFactor: pictures ? 2 : 1 })
let page, touch
const problems = []
async function open() {
  page = await context.newPage()
  page.setDefaultTimeout(8000)
  page.on('pageerror', (e) => problems.push(e.message))
  page.on('console', (m) => m.type() === 'error' && !m.text().includes('WebSocket') && problems.push(m.text()))
  touch = await context.newCDPSession(page)
  await page.goto(address)
  return page
}
let n = 0
const bright = { style: '#shade{display:none}' } // also after the brightness was turned down
const picture = (name) => pictures && page.waitForTimeout(350).then(() => page.screenshot({ ...bright, path: `${pictures}/${String(++n).padStart(2, '0')}-${name}.png` }))
const button = (name, exact = true) => page.getByRole('button', { name, exact })
const dialog = (name) => page.getByRole('dialog', { name })
const area = (name) => page.getByRole('region', { name })
const status = (text) => page.locator('#status', { hasText: text }).waitFor()
const tiles = () => page.locator('.tile').evaluateAll((all) => all.map((t) => t.dataset.metric))

// Real touches, through Chromium itself, so holding and swiping are tested as they are on the unit.
async function finger(points, hold = 0) {
  const c = touch
  const at = ([x, y]) => [{ x, y }]
  await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: at(points[0]) })
  if (hold) await page.waitForTimeout(hold)
  for (const p of points.slice(1)) {
    await page.waitForTimeout(16) // as fast as a real screen, because Chromium treats faster ones differently
    await c.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: at(p) })
  }
  await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] })
}
const middle = async (locator) => {
  const b = await locator.boundingBox()
  return [b.x + b.width / 2, b.y + b.height / 2]
}
const swipe = (up) => finger(up ? [[500, 450], [500, 350], [500, 200]] : [[500, 200], [500, 300], [500, 450]])
const ask = (event, data = {}) => page.evaluate(([e, d]) => window.foss(e, d), [event, data])

/** Small enough to read, big enough to touch, and nothing cut off. */
async function fits(where) {
  const bad = await page.evaluate(() => {
    const out = []
    for (const el of document.querySelectorAll('button:not(.tile):not(:disabled), input')) {
      const r = el.getBoundingClientRect()
      if (r.width && (r.height < 38 || r.width < 30)) out.push(`too small to touch: ${el.getAttribute('aria-label') ?? el.textContent} ${Math.round(r.width)}×${Math.round(r.height)}`)
    }
    for (const el of document.querySelectorAll('.tile .value, .tile .label, #status, #pages, #club, #shotInfo, h1, .chip')) {
      const r = el.getBoundingClientRect(), box = (el.closest('.tile') ?? document.body).getBoundingClientRect()
      if (r.left < box.left - 1 || r.right > box.right + 1 || el.scrollWidth > el.clientWidth + 2 && el.clientWidth) out.push(`cut off: ${el.textContent}`)
    }
    const h = document.querySelector('main > header')
    if (h && h.scrollWidth > h.clientWidth + 1) out.push(`the top bar is too full: ${h.scrollWidth} of ${h.clientWidth}`)
    return out
  })
  assert.deepEqual(bad, [], where)
}
async function setUp() {
  await area('Alignment').waitFor({ timeout: 60000 })
  await button('Done').tap()
  await status('Ready')
}
async function hit(number) {
  await ask('simulate_shot')
  await page.locator('#shotInfo', { hasText: `Shot ${number}` }).waitFor()
}

const runs = {
  // From switching on to numbers, then every page and menu.
  async everything() {
    await open()
    await area('Leveling').waitFor({ timeout: 20000 })
    await fits('leveling'); await picture('leveling-feet')
    await page.locator('.count').waitFor({ timeout: 40000 })
    await picture('leveling-wait')
    await area('Alignment').waitFor({ timeout: 40000 })
    await page.locator('.zone.good').first().waitFor()
    await fits('alignment')

    // The line follows a finger, in both pictures, and the buttons turn it 0.1° at a time.
    const line = () => page.locator('.line').evaluateAll((l) => l.map((x) => x.getAttribute('points')))
    const before = await line()
    const [x, y] = await middle(page.locator('.views svg').first())
    await finger([[x, y], [x - 6, y - 40], [x - 14, y - 60]])
    await page.waitForFunction((b) => [...document.querySelectorAll('.line')].every((l, i) => l.getAttribute('points') !== b[i]), before)
    await button('Straight ahead').tap()
    await page.locator('.turn', { hasText: 'Straight ahead' }).waitFor()
    for (let i = 1; i <= 15; i++) {
      await button('Turn right').tap()
      await page.locator('.turn', { hasText: `${(i / 10).toFixed(1)}° right` }).waitFor()
    }
    await page.waitForTimeout(700)
    await picture('alignment')
    await button('Done').tap()
    await status('Ready')
    assert.equal(await page.locator('.value:not(.missed)').count(), 0) // no shot yet, so no numbers

    // Clubs, then shots
    await button('Choose club').tap()
    await fits('clubs'); await picture('clubs')
    await dialog('Choose club').getByRole('button', { name: '7 Iron' }).tap()
    await page.locator('#club', { hasText: '7 Iron' }).waitFor()
    for (const i of [1, 2, 3, 4]) await hit(i)
    await page.locator('.tile[data-metric=path] .value:not(.missed)').waitFor()
    await status('Ready')
    await fits('overview'); await picture('overview')
    // A direction is + or −, and the unit is beside the name
    assert.match(await page.locator('.tile[data-metric=path] .value').innerText(), /^([+−]\d+\.\d|0\.0)°$/)
    assert.equal((await page.locator('.tile[data-metric=carry] .label small').innerText()).toLowerCase(), 'yds')

    // Swipe through the pages and back
    const names = ['Club data', 'Impact', 'Ball flight', 'Overview']
    for (const name of names) {
      await swipe(true)
      await page.locator('#pages', { hasText: name }).waitFor()
      await fits(name)
      if (name !== 'Overview') await picture(name.toLowerCase().replace(' ', '-'))
    }
    await swipe(false)
    await page.locator('#pages', { hasText: 'Ball flight' }).waitFor()
    await button('Displays').tap()
    await dialog('Displays').getByRole('button', { name: 'Overview' }).tap()

    // Tap for its last shots, hold to change it
    await finger([await middle(page.locator('.tile[data-metric=ball]'))])
    await dialog('Ball speed · Shot 4').getByText('7 Iron · 4 shots').waitFor()
    await fits('detail'); await picture('detail')
    await button('Close').tap()
    await finger([await middle(page.locator('.tile[data-metric=ball]'))], 650)
    await dialog('Change tile · Ball speed').waitFor()
    assert.equal(await page.locator('.tabs .on').innerText(), 'Ball')
    await fits('pick'); await picture('change-tile')
    await button('Flight').tap()
    await button('Total distance').tap()
    await page.locator('.tile[data-metric=total]').waitFor()
    assert(!(await tiles()).includes('ball'))

    // A quick swipe isn't a hold, and a hold isn't a swipe
    await finger([[500, 300], [560, 302]], 650)
    await dialog('Change tile').waitFor()
    await button('Close').tap()

    // Every layout
    for (const count of [1, 2, 3, 4, 8, 6]) {
      await button('Settings').tap()
      await button(`${count} tiles`).tap()
      if (count === 8) { await fits('tile settings'); await picture('tile-settings') }
      await dialog('Settings').getByRole('button', { name: 'Done' }).tap()
      assert.equal((await tiles()).length, count)
      await fits(`${count} tiles`)
      if (count === 8) await picture('eight-tiles')
    }

    // Settings of the unit
    await button('Settings').tap()
    await button('Unit', true).tap()
    await fits('unit settings')
    const choose = async (group, name) => {
      const g = page.getByRole('group', { name: group, exact: true })
      await g.getByRole('button', { name, exact: true }).tap()
      return g
    }
    await (await choose('Ball', 'RCT')).locator('.chosen', { hasText: 'RCT' }).waitFor()
    await (await choose('Dots on the ball', 'Yes')).locator('.chosen', { hasText: 'Yes' }).waitFor()
    await (await choose('Leveling wait', 'Leveling wait, more')).locator('.step', { hasText: '6 s' }).waitFor()
    await (await choose('Unit to ball', 'Unit to ball, less')).locator('.step', { hasText: '5.75 ft' }).waitFor()
    await picture('unit-settings')
    await (await choose('Golfer', 'Left-handed')).locator('.chosen', { hasText: 'Left' }).waitFor()
    await button('Close').tap()
    await hit(5)
    await page.locator('.tile[data-metric=impact] svg[style*=scaleX]').waitFor() // a left-handed club

    // Brightness never goes black
    await button('Brightness').tap()
    await page.getByRole('slider').fill('20')
    await page.waitForFunction(() => document.querySelector('#shade').style.opacity === '0.64')
    await fits('brightness')
    await button('Done').tap()

    // Delete, undo, delete again, bring back from the history
    await button('Delete this shot').tap()
    await page.locator('#shotInfo', { hasText: 'Shot 4' }).waitFor()
    await picture('undo')
    await button('Undo').tap()
    await page.locator('#shotInfo', { hasText: 'Shot 5' }).waitFor()
    await button('Delete this shot').tap()
    await page.locator('#shotInfo', { hasText: 'Shot 4' }).waitFor()
    await button('Shot history').tap()
    await page.locator('.historyRow').nth(3).waitFor()
    await fits('history'); await picture('history')
    assert.equal(await page.locator('.historyRow').count(), 4)
    await button('Fix its tags').first().tap()
    await dialog('Fix its tags').getByRole('button', { name: 'Outdoor' }).tap()
    await button('Go back').tap()
    await button('Deleted (1)').tap()
    await button('Bring back').tap()
    await button('Shots').tap()
    await page.locator('.historyRow').nth(4).waitFor()
    // An older shot can be looked at, and the next one hit takes its place
    await page.locator('.historyRow .history', { hasText: '#2' }).tap()
    await page.locator('#shotInfo', { hasText: 'Shot 2' }).waitFor()
    await hit(6)
    assert.equal((await ask('get_history')).shots.filter((s) => s.location === 'outdoor').length, 1)

    // Every kind of club has its own drawing. A putt has no carry.
    await swipe(true); await page.locator('#pages', { hasText: 'Club data' }).waitFor()
    await swipe(true); await page.locator('#pages', { hasText: 'Impact' }).waitFor()
    const drawings = new Set()
    let number = 6
    for (const club of ['Driver', '3 Wood', '5 Hybrid', '7 Iron', 'Sand wedge']) {
      await button('Choose club').tap()
      await dialog('Choose club').getByRole('button', { name: club, exact: true }).tap()
      await page.locator('#club', { hasText: club }).waitFor()
      await hit(++number)
      await page.locator('.tile[data-metric=impact]', { hasText: 'Not measured' }).waitFor() // pretend shots have no hit on the face
      drawings.add(await page.locator('.head .edge').getAttribute('d'))
      await fits(club)
    }
    await button('Displays').tap()
    await dialog('Displays').getByRole('button', { name: 'Overview' }).tap()
    await page.locator('.tile[data-metric=carry]').waitFor()

    // Picking the putter is putting mode: its own page, and nothing that flies
    await button('Choose club').tap()
    await dialog('Choose club').getByRole('button', { name: 'Putter', exact: true }).tap()
    await page.locator('#pages', { hasText: 'Putting' }).waitFor()
    // The last full swing goes off the screen, and stays in the history
    const empty = async () => {
      await page.locator('#shotInfo').waitFor({ state: 'detached' })
      assert.deepEqual(new Set(await page.locator('.tile .value').allInnerTexts()), new Set(['–']))
      assert.equal(await page.locator('.head .hit, .head .hitLine, .noHit').count(), 0)
    }
    await empty(); await fits('putting before a putt'); await picture('putting-empty')
    assert.equal((await ask('get_history')).shots.length, number)
    await hit(++number)
    await page.locator('.tile[data-metric=roll] .value:not(.missed)').waitFor()
    await page.locator('.tile[data-metric=roll]', { hasText: 'estimated' }).waitFor()
    assert.deepEqual(await tiles(), ['roll', 'ball', 'direction', 'path', 'impact', 'club'])
    await page.locator('.tile[data-metric=impact]', { hasText: /mm (heel|toe)|Center/ }).waitFor() // no height on a putt, so a line and not a dot
    assert.deepEqual([await page.locator('.head .hitLine').count(), await page.locator('.head .hit').count()], [1, 0])
    await status('Ready')
    await fits('putting'); await picture('putting')
    // A practice stroke is no shot and no failure, and the screen doesn't wait for one
    const shots = await page.locator('#shotInfo').innerText()
    const said = page.evaluate(() => new Promise((done) => {
      const el = document.querySelector('#status'), all = []
      new MutationObserver(() => all.push(el.textContent)).observe(el, { childList: true, characterData: true, subtree: true })
      setTimeout(() => done(all), 1200)
    }))
    await ask('simulate_shot', { practice: true })
    const heard = await said
    assert(heard.includes('Reading shot') && heard.at(-1) === 'Ready' && !heard.some((t) => t.includes('Couldn')), heard.join())
    assert.equal(await page.locator('#shotInfo').innerText(), shots)
    await swipe(true); await page.locator('#pages', { hasText: 'Impact' }).waitFor()
    drawings.add(await page.locator('.head .edge').getAttribute('d'))
    assert.equal(drawings.size, 6)
    await swipe(true); await page.locator('#pages', { hasText: 'Putting' }).waitFor()

    // A faster green makes the same putt roll farther, once its own green speed is corrected
    const roll = async () => Number(await page.locator('.tile[data-metric=roll] .value').innerText())
    const slow = await roll()
    await button('Shot history').tap()
    await fits('putts in the history')
    await button('Fix its tags').first().tap()
    for (let i = 1; i <= 4; i++) {
      await button('Green speed, more').tap()
      await page.locator('.step', { hasText: `${(10 + i / 2).toFixed(1)} ft` }).waitFor()
    }
    await fits('tags of a putt')
    await button('Close').tap()
    await page.waitForFunction((was) => Number(document.querySelector('.tile[data-metric=roll] .value').textContent) > was, slow)
    await ask('simulate_shot', { fail: true })
    await status('Couldn’t read that one')
    await button('Settings').tap()
    await button('Unit', true).tap()
    await (await choose('Green speed', 'Green speed, more')).locator('.step', { hasText: '10.5 ft' }).waitFor()
    await button('Close').tap()

    await button('Choose club').tap()
    await dialog('Choose club').getByRole('button', { name: '7 Iron' }).tap()
    await page.locator('#pages', { hasText: 'Overview' }).waitFor()
    await page.locator('.tile[data-metric=carry]').waitFor()
    await empty() // and the putt goes when putting is over

    // A shot that couldn't be read says so
    await ask('simulate_shot', { fail: true })
    await status('Couldn’t read that one')
    await picture('missed-shot')
  },

  // Everything set above is still there after the server was started again.
  async again() {
    await open()
    await page.locator('#tiles').waitFor({ timeout: 60000 })
    await page.locator('#club', { hasText: '7 Iron' }).waitFor()
    // The newest shot is a putt, so it's only shown when it's picked
    await button('Shot history').tap()
    await page.locator('.historyRow .history', { hasText: '#12' }).tap()
    await page.locator('#shotInfo', { hasText: 'Shot 12' }).waitFor()
    assert((await tiles()).includes('total'))
    assert.equal(await page.locator('#shade').evaluate((e) => e.style.opacity), '0.64')
    await button('Settings').tap()
    await button('Unit').tap()
    for (const [group, value] of [['Ball', 'RCT'], ['Golfer', 'Left-handed']])
      await page.getByRole('group', { name: group, exact: true }).locator('.chosen', { hasText: value }).waitFor()
    await page.getByRole('group', { name: 'Leveling wait' }).getByText('6 s').waitFor()
    await page.getByRole('group', { name: 'Target line' }).getByText('1.5° right').waitFor()

    // Packing up asks first, and ends with the red button
    await button('Pack up').tap()
    await dialog('Pack up?').waitFor()
    await picture('pack-up')
    await button('Fold the feet and turn off').tap()
    await area('Leveling').getByText('Feet folding').waitFor()
    await page.locator('#off').waitFor({ timeout: 40000 })
  },

  // Real shots, with nothing checked against the TrackMan yet: no other number is anywhere.
  async unproven() {
    await open()
    await setUp()
    await page.locator('#shotInfo', { hasText: 'Shot 1' }).waitFor()
    const allowed = ['Ball speed', 'Club speed', 'Smash factor', 'Carry']
    const { deleted, shots } = await ask('get_history')
    assert.equal(deleted.length, 0)
    assert(shots[0].trial_launch_angle_vertical !== undefined, 'the shot has a number on trial')
    const every = new Set()
    const read = async () => (await page.locator('body').innerText()).split('\n').forEach((t) => every.add(t.trim().toLowerCase()))
    await read(); await fits('unproven'); await picture('unproven')
    assert.deepEqual((await tiles()).sort(), ['ball', 'carry', 'club', 'impact', 'smash'])
    // The club face is there as a picture, and says it has no hit on it. The two pages with nothing to show aren't.
    await page.locator('.tile[data-metric=impact]', { hasText: 'Not measured' }).waitFor()
    assert.equal(await page.locator('.head .hit').count(), 0)
    await swipe(true)
    await page.locator('#pages', { hasText: 'Impact' }).waitFor()
    await read(); await fits('unproven impact'); await picture('unproven-impact')
    await swipe(true)
    await page.locator('#pages', { hasText: 'Overview' }).waitFor()
    await button('Displays').tap(); await read()
    await button('Close').tap()
    await button('Settings').tap(); await read()
    await button('Close').tap()
    await button('Shot history').tap(); await read()
    await button('Close').tap()
    await finger([await middle(page.locator('.tile').first())], 650)
    for (const tab of await page.locator('.tabs button').all()) { await tab.tap(); await read() }
    await button('Close').tap()
    // Putting needs the cameras, and there are none here. Nothing about a putt has passed either.
    await button('Choose club').tap()
    await dialog('Choose club').getByRole('button', { name: 'Putter', exact: true }).tap()
    await status('Putting needs the cameras')
    await page.locator('#nothing').waitFor()
    assert.deepEqual(await tiles(), [])
    await fits('unproven putting'); await picture('unproven-putting')
    await read()
    for (const word of ['Roll distance', 'Launch angle', 'Launch direction', 'Spin', 'Backspin', 'Club path', 'Attack', 'Face', 'Loft', 'Swing plane', 'Offset', 'Height', 'Total distance', 'Apex', 'Offline', 'Descent', 'Low point'])
      for (const t of every) assert(!t.startsWith(word.toLowerCase()), `${t} is on the screen`)
    for (const a of allowed) assert(every.has(a.toLowerCase()), a)
  },
}

try {
  await runs[what]()
  assert.deepEqual(problems, [])
  console.log('fine')
} catch (error) {
  if (page) await page.screenshot({ path: `${process.env.FAILED ?? '/tmp'}/failed.png` })
  console.error(error)
  process.exitCode = 1
} finally {
  await browser.close()
}
