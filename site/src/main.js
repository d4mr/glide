import './style.css'
import { DotField } from './field.js'
import { gain } from './curve.js'
import { Stage } from './stage.js'

// The hero is one big trackpad: your pointer is a finger on it.
const hero = document.querySelector('.hero')
const sky = new DotField(document.querySelector('.sky'), { ppm: () => 9, spacing: 2.7, rest: 0.17 })
const place = e => { const r = hero.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top } }
hero.addEventListener('pointermove', e => {
  if (e.pointerType === 'touch') return
  sky.touch(e.target.closest('.phone') ? [] : [{ id: 1, ...place(e) }], performance.now(), { tap: false })
})
hero.addEventListener('pointerleave', () => sky.touch([], performance.now(), { tap: false }))
hero.addEventListener('pointerdown', e => {
  if (e.target.closest('.phone, a, button')) return
  const p = place(e)
  sky.ripple(p.x, p.y, 0.9)
})

const stage = new Stage(document.querySelector('.stage'))
const chips = [...document.querySelectorAll('[data-gesture]')]
for (const chip of chips) chip.addEventListener('click', () => stage.request(chip.dataset.gesture))
stage.addEventListener('gesture', e => {
  for (const chip of chips) chip.classList.toggle('on', chip.dataset.gesture === e.detail)
})

// The first tile plays real gestures on its own patch of dots.
const demo = document.querySelector('.gestures canvas')
const dots = new DotField(demo, { ppm: () => 7, rest: 0.26 })
const calm = matchMedia('(prefers-reduced-motion: reduce)')
let showing = false
const play = now => {
  if (!showing || calm.matches) return
  const t = now % 9000, n = Math.floor(t / 3000) + 1, p = (t % 3000) / 1700
  const w = demo.clientWidth, h = demo.clientHeight, e = p * p * (3 - 2 * p)
  const from = [[.25, .42], [.5, .5], [.7, .3]][n - 1], to = [[.75, .22], [.5, .16], [.3, .3]][n - 1]
  dots.touch(p > 1 ? [] : Array.from({ length: n }, (_, i) => {
    const k = i - (n - 1) / 2
    return { id: i, x: (from[0] + (to[0] - from[0]) * e + k * .15) * w, y: (from[1] + (to[1] - from[1]) * e + Math.abs(k) * .04) * h }
  }), now, { tap: false })
  requestAnimationFrame(play)
}
new IntersectionObserver(([e]) => { const was = showing; showing = e.isIntersecting; if (showing && !was) requestAnimationFrame(play) }).observe(demo)

// The packet a pointer move becomes, exactly as GlideProtocol.swift writes it.
const cells = [...document.querySelectorAll('.bytes b')]
const read = { delta: document.querySelector('#delta'), clock: document.querySelector('#clock') }
let restX = 0, restY = 0
const hex = v => (v & 0xff).toString(16).padStart(2, '0')
stage.addEventListener('motion', ({ detail: { dx, dy, speed } }) => {
  const qx = Math.round(dx * 16 + restX), qy = Math.round(dy * 16 + restY)
  restX += dx * 16 - qx; restY += dy * 16 - qy
  const t = Math.round(performance.now() * 4) & 0xffff
  ;[1, qx >> 8, qx, qy >> 8, qy, t >> 8, t].forEach((v, i) => { cells[i].textContent = hex(v) })
  read.delta.textContent = `${(qx / 16).toFixed(2)}, ${(qy / 16).toFixed(2)} pt`
  read.clock.textContent = `${(t / 4000).toFixed(3)} s`
  mark(speed)
})

// The acceleration curve, and where the finger is on it right now.
const TOP = 400, W = 520, H = 260
const peak = Math.max(...Array.from({ length: 200 }, (_, i) => gain((i + 1) * TOP / 200)))
const X = v => 40 + Math.min(v, TOP) / TOP * (W - 56), Y = g => H - 34 - g / (peak * 1.12) * (H - 54)
const plot = document.querySelector('#curve')
const points = Array.from({ length: 201 }, (_, i) => { const v = Math.max(i * TOP / 200, 0.5); return `${X(v).toFixed(1)},${Y(gain(v)).toFixed(1)}` })
plot.querySelector('.line').setAttribute('d', `M${points.join('L')}`)
plot.querySelector('.area').setAttribute('d', `M${X(0)},${Y(0)}L${points.join('L')}L${X(TOP)},${Y(0)}Z`)
const grid = plot.querySelector('.grid')
const add = (tag, attrs, text) => {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag)
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v)
  if (text) el.textContent = text
  grid.append(el)
}
for (let g = 0; g <= peak * 1.1; g += peak > 12 ? 5 : 2) {
  add('line', { x1: X(0), x2: X(TOP), y1: Y(g), y2: Y(g) })
  add('text', { x: 30, y: Y(g) + 4, 'text-anchor': 'end' }, `${g}×`)
}
for (const v of [0, 200, 400]) add('text', { x: X(v), y: H - 12, 'text-anchor': v === 400 ? 'end' : 'middle' }, v === 400 ? '400 mm/s' : v)
const dot = plot.querySelector('.now')
const mark = speed => { dot.setAttribute('cx', X(speed)); dot.setAttribute('cy', Y(gain(speed))) }
mark(60)
