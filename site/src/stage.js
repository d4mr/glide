// A phone and a Mac you can try on the page. Real fingers, a mouse and the
// scripted hand all go through the same gesture rules as the iPhone app
// (GlideRemote/TrackpadSurface.swift).
import { DotField } from './field.js'
import { gain, MM_PER_POINT } from './curve.js'

const SCREEN = { w: 864, h: 565 }
const WINDOW = { w: 416, h: 370, bar: 40, x: 392, y: 92 }
const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi)
const TRACKS = [['Long Throw', 225], ['Thermals', 40], ['Soft Landing', 330]] // title, cover hue
const PHONE_POINTS = 408 // width of the trackpad on a 6.9-inch iPhone

export class Stage extends EventTarget {
  constructor(root) {
    super()
    const $ = s => root.querySelector(s)
    this.root = root
    this.pad = $('.pad'); this.hint = $('.pad-hint')
    this.screen = $('.screen'); this.desk = $('.desk')
    this.cursor = $('.cursor'); this.window = $('.window'); this.doc = $('.doc'); this.menu = $('.menu')
    this.rows = [...this.doc.querySelectorAll('li')]
    this.field = new DotField($('.pad canvas'), { ppm: w => w / (PHONE_POINTS / 6), corner: w => w * 28 / PHONE_POINTS })
    this.quiet = matchMedia('(prefers-reduced-motion: reduce)')
    this.fingers = new Map()
    this.lastInput = -Infinity
    this.media = { playing: false, volume: 8, muted: false, track: 0 }
    this.setMode('trackpad')
    this.reset()

    new ResizeObserver(() => {
      this.desk.style.transform = `scale(${this.screen.clientWidth / SCREEN.w})`
      this.scale = PHONE_POINTS / this.pad.clientWidth
    }).observe(this.screen)

    this.#listen(root)
    this.onScreen = false
    new IntersectionObserver(([e]) => { this.onScreen = e.isIntersecting; if (e.isIntersecting) this.#run() }).observe(this.pad)
  }

  // ── The Mac ──────────────────────────────────────────────

  reset() {
    Object.assign(this, { x: 806, y: 410, wx: WINDOW.x, wy: WINDOW.y, scroll: 0, space: 0, overview: false, selected: -1, dragging: false })
    this.menu.hidden = true
    this.paint()
  }

  paint() {
    this.cursor.style.transform = `translate(${this.x}px, ${this.y}px)`
    this.window.style.transform = `translate(${this.wx}px, ${this.wy}px)`
    this.doc.style.transform = `translateY(${-this.scroll}px)`
    this.desk.dataset.space = this.space
    this.desk.classList.toggle('overview', this.overview)
    this.rows.forEach((row, i) => row.classList.toggle('on', i === this.selected))
  }

  /** Tells the page which gesture is happening, whoever is making it. */
  say(name) {
    if (name === this.said) return
    this.said = name
    this.dispatchEvent(new CustomEvent('gesture', { detail: name }))
  }

  /** dx, dy in phone points over `ms`. */
  move(dx, dy, ms) {
    const length = Math.hypot(dx, dy)
    if (!length) return
    const speed = length * MM_PER_POINT / Math.max(ms, 2) * 1000
    this.speed = (this.speed ?? speed) + (speed - (this.speed ?? speed)) * 0.5
    // This desktop is a bit over half as wide as a real one, so strokes cover as much less ground.
    const g = gain(this.speed) * 0.6
    const nx = clamp(this.x + dx * g, 0, SCREEN.w - 6), ny = clamp(this.y + dy * g, 0, SCREEN.h - 8)
    if (this.dragging) { this.wx = clamp(this.wx + nx - this.x, -200, 760); this.wy = clamp(this.wy + ny - this.y, 28, 480) }
    this.x = nx; this.y = ny
    this.say(this.dragging ? 'drag' : 'move')
    this.dispatchEvent(new CustomEvent('motion', { detail: { dx, dy, speed: this.speed } }))
    this.paint()
  }

  wheel(dx, dy) {
    this.say('scroll')
    if (this.space || this.overview) return
    this.scroll = clamp(this.scroll - dy * 1.1, 0, Math.max(0, this.doc.scrollHeight - this.doc.parentElement.clientHeight))
    this.paint()
  }

  click(right = false) {
    this.say(right ? 'right' : 'tap')
    this.cursor.classList.remove('press'); void this.cursor.offsetWidth; this.cursor.classList.add('press')
    if (right) {
      this.menu.hidden = false
      this.menu.style.transform = `translate(${Math.min(this.x, 690)}px, ${Math.min(this.y, 420)}px)`
      return
    }
    this.menu.hidden = true
    if (this.overview) { this.overview = false } else if (!this.space) {
      const y = this.y - this.wy - WINDOW.bar + this.scroll
      if (this.#over(WINDOW.bar)) this.selected = this.rows.findIndex(r => y >= r.offsetTop - this.doc.offsetTop && y < r.offsetTop - this.doc.offsetTop + r.offsetHeight)
    }
    this.paint()
  }

  grab(on) {
    this.dragging = on && !this.space && !this.overview
      && this.#over()
  }

  /** Is the pointer over the document window, below `from`? */
  #over(from = 0) {
    return this.x > this.wx && this.x < this.wx + WINDOW.w && this.y > this.wy + from && this.y < this.wy + WINDOW.h
  }

  swipe(way) {
    this.menu.hidden = true
    if (way === 'left') { this.space = 1; this.say('space') }
    if (way === 'right') { this.space = 0; this.say('space') }
    if (way === 'up') { this.overview = true; this.say('control') }
    if (way === 'down') { this.overview = false; this.say('control') }
    this.paint()
  }

  // ── The media remote ─────────────────────────────────────

  setMode(mode) {
    this.mode = mode
    this.root.dataset.mode = mode
    for (const b of this.root.querySelectorAll('[data-mode]')) b.setAttribute('aria-pressed', b.dataset.mode === mode)
    if (mode === 'remote') { this.g = null; this.grab(false); this.menu.hidden = true; this.touch([]); this.say(null) }
    this.paintMedia()
  }

  press(key) {
    const m = this.media
    if (key === 'play') m.playing = !m.playing
    if (key === 'next') m.track = (m.track + 1) % TRACKS.length
    if (key === 'previous') m.track = (m.track + TRACKS.length - 1) % TRACKS.length
    if (key === 'mute') m.muted = !m.muted
    if (key === 'up' || key === 'down') { m.volume = clamp(m.volume + (key === 'up' ? 1 : -1), 0, 16); m.muted = false }
    if (key === 'next' || key === 'previous') { // a new track starts from the beginning
      const time = this.root.querySelector('.time i')
      time.style.animationName = 'none'; void time.offsetWidth; time.style.animationName = ''
    }
    this.paintMedia()
  }

  paintMedia() {
    const $ = s => this.root.querySelector(s), m = this.media, [title, hue] = TRACKS[m.track]
    const level = m.muted ? 0 : m.volume
    this.root.classList.toggle('playing', m.playing)
    this.root.classList.toggle('silent', !level)
    $('[data-media=mute]').setAttribute('aria-pressed', m.muted)
    for (const el of this.root.querySelectorAll('.title')) el.textContent = title
    $('.art span').textContent = m.playing ? 'The Paper Gliders' : 'Paused · The Paper Gliders'
    $('[data-media=play]').setAttribute('aria-label', m.playing ? 'Pause' : 'Play')
    $('.cover').style.setProperty('--hue', hue)
    $('.level i').style.transform = `scaleX(${level / 16})`
  }

  // ── Gestures ─────────────────────────────────────────────

  /** One frame of fingers, in CSS pixels on the pad. */
  touch(contacts, now = performance.now()) {
    this.field.touch(contacts, now)
    this.hint.classList.toggle('gone', contacts.length > 0)
    const before = this.fingers
    this.fingers = new Map(contacts.map(c => [c.id, c]))
    if (!contacts.length) { if (this.g) this.#lift(now); return }

    const mid = { x: 0, y: 0 }
    for (const c of contacts) { mid.x += c.x / contacts.length; mid.y += c.y / contacts.length }
    if (!this.g) {
      this.speed = undefined
      this.g = { start: now, most: 0, travel: 0, armed: now - (this.tapEnd ?? -1e9) < 300, sx: 0, sy: 0 }
    }
    const g = this.g
    const same = before.size === contacts.length && contacts.every(c => before.has(c.id))
    if (contacts.length > g.most) g.most = contacts.length
    if (g.most > 1) g.armed = false
    if (!same) { g.mid = mid; g.last = now; return }

    const dx = (mid.x - g.mid.x) * this.scale, dy = (mid.y - g.mid.y) * this.scale, ms = now - g.last
    if (!dx && !dy) return
    g.mid = mid; g.last = now; g.travel += Math.abs(dx) + Math.abs(dy)
    if (g.most >= 3) {
      if (contacts.length < 3 || g.fired) return
      g.sx += dx; g.sy += dy
      if (Math.max(Math.abs(g.sx), Math.abs(g.sy)) < 45) return
      g.fired = true
      this.swipe(Math.abs(g.sx) > Math.abs(g.sy) ? (g.sx < 0 ? 'left' : 'right') : (g.sy < 0 ? 'up' : 'down'))
    } else if (g.most === 2) {
      if (contacts.length === 2 && g.travel > 6) this.wheel(dx, dy)
    } else {
      if (g.armed && g.travel > 3) { g.armed = false; g.drag = true; this.grab(true) }
      this.move(dx, dy, ms)
    }
  }

  #lift(now) {
    const g = this.g
    this.g = null
    if (g.drag) { this.grab(false); return }
    if (now - g.start < 250 && g.travel < 12 && g.most < 3) {
      this.click(g.most === 2)
      if (g.most === 1) this.tapEnd = now
    }
  }

  // ── Input ────────────────────────────────────────────────

  #listen(root) {
    const pad = this.pad
    const at = e => { const r = pad.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top } }
    const mine = () => { this.lastInput = performance.now(); if (this.playing) { this.playing = null; this.g = null; this.grab(false) } }

    const touches = e => {
      e.preventDefault(); mine()
      this.touch([...e.targetTouches].map(t => ({ id: t.identifier, ...at(t) })))
    }
    for (const type of ['touchstart', 'touchmove', 'touchend', 'touchcancel']) pad.addEventListener(type, touches, { passive: false })

    // A mouse over the pad is one finger. Pressing taps, or drags if it moves.
    let last = null, engaged = 0, down = null, wheelTimer = 0, spin = { x: 0, y: 0 }
    pad.addEventListener('pointermove', e => {
      if (e.pointerType === 'touch') return
      mine()
      const p = at(e), now = performance.now()
      this.field.touch([{ id: 'mouse', ...p }], now, { tap: false })
      this.hint.classList.add('gone')
      if (last) {
        const dx = (p.x - last.x) * this.scale, dy = (p.y - last.y) * this.scale
        engaged += Math.abs(dx) + Math.abs(dy)
        if (down && !down.drag) { down.travel += Math.hypot(dx, dy); if (down.travel > 4) { down.drag = true; this.grab(true) } }
        this.move(dx, dy, now - last.t)
      }
      last = { ...p, t: now }
    })
    pad.addEventListener('pointerdown', e => {
      if (e.pointerType === 'touch') return
      mine(); pad.setPointerCapture(e.pointerId)
      down = { travel: 0, drag: false, right: e.button === 2 }
      const p = at(e); this.field.ripple(p.x, p.y)
    })
    pad.addEventListener('pointerup', e => {
      if (e.pointerType === 'touch' || !down) return
      if (down.drag) this.grab(false); else this.click(down.right)
      down = null
    })
    pad.addEventListener('contextmenu', e => e.preventDefault())
    pad.addEventListener('pointerleave', e => {
      if (e.pointerType === 'touch') return
      last = null; engaged = 0; down = null; this.speed = undefined
      this.grab(false); this.field.touch([]); this.hint.classList.remove('gone')
    })
    // Scrolling belongs to the page unless you're clearly using the pad.
    pad.addEventListener('wheel', e => {
      if (engaged < 60 || e.ctrlKey) return
      e.preventDefault(); mine()
      spin.x = clamp(spin.x - e.deltaX * 0.25, -60, 60); spin.y = clamp(spin.y - e.deltaY * 0.25, -60, 60)
      const p = at(e)
      this.field.touch([-1, 1].map(s => ({ id: `wheel${s}`, x: p.x + s * 24 + spin.x, y: p.y + spin.y })), performance.now(), { tap: false })
      this.wheel(-e.deltaX, -e.deltaY)
      clearTimeout(wheelTimer)
      wheelTimer = setTimeout(() => { spin = { x: 0, y: 0 }; this.field.touch([], performance.now(), { tap: false }) }, 160)
    }, { passive: false })

    for (const b of root.querySelectorAll('[data-mode]')) b.addEventListener('click', () => { mine(); this.setMode(b.dataset.mode) })
    for (const b of root.querySelectorAll('[data-media]')) b.addEventListener('click', () => { mine(); this.press(b.dataset.media) })
    root.querySelector('.time i').addEventListener('animationend', () => this.press('next'))
    root.querySelector('[data-click=left]').addEventListener('click', () => { mine(); this.click() })
    root.querySelector('[data-click=right]').addEventListener('click', () => { mine(); this.click(true) })
  }

  // ── The scripted hand ────────────────────────────────────

  static hand = {
    move: [{ n: 1, ms: 1500, from: [0.72, 0.5], to: [0.34, 0.42], bend: 0.1 }],
    tap: [{ n: 1, ms: 90, from: [0.4, 0.46], to: [0.4, 0.46] }],
    right: [{ n: 2, ms: 110, from: [0.5, 0.5], to: [0.5, 0.5] }],
    scroll: [{ n: 2, ms: 1100, from: [0.5, 0.78], to: [0.5, 0.3], bend: 0.05 }, { wait: 350 },
             { n: 2, ms: 1100, from: [0.5, 0.3], to: [0.5, 0.78], bend: -0.05 }],
    drag: [{ n: 1, ms: 90, from: [0.66, 0.46], to: [0.66, 0.46] }, { wait: 120 },
           { n: 1, ms: 1500, from: [0.66, 0.46], to: [0.4, 0.5], bend: -0.08 }],
    space: [{ n: 3, ms: 600, from: [0.72, 0.5], to: [0.34, 0.48] }, { wait: 1300 },
            { n: 3, ms: 600, from: [0.32, 0.5], to: [0.7, 0.48] }],
    control: [{ n: 3, ms: 600, from: [0.5, 0.72], to: [0.5, 0.34] }, { wait: 1300 },
              { n: 1, ms: 90, from: [0.5, 0.5], to: [0.5, 0.5] }],
  }

  /** Plays one gesture; returns whether it got to finish. */
  async play(name) {
    const token = (this.playing = { name })
    this.touch([])
    this.said = null; this.say(name)
    const frame = () => new Promise(requestAnimationFrame)
    const alive = () => this.playing === token
    if (name === 'drag' || name === 'move') { // start somewhere the gesture makes sense
      this.space = 0; this.overview = false; this.menu.hidden = true
      if (name === 'drag') { if (this.wx < 300) { this.wx = WINDOW.x; this.wy = WINDOW.y } this.x = this.wx + 230; this.y = this.wy + 20 }
      else { this.x = 806; this.y = 410 }
      this.paint()
      await frame()
    }
    for (const s of Stage.hand[name]) {
      const start = performance.now()
      for (;;) {
        const now = await frame()
        if (!alive()) return false
        const t = clamp((now - start) / (s.ms ?? s.wait), 0, 1)
        if (s.n && t < 1) {
          const e = t * t * (3 - 2 * t), arc = Math.sin(e * Math.PI) * (s.bend ?? 0)
          const w = this.pad.clientWidth, h = this.pad.clientHeight
          const x = s.from[0] + (s.to[0] - s.from[0]) * e + arc, y = s.from[1] + (s.to[1] - s.from[1]) * e + arc * 0.4
          this.touch(Array.from({ length: s.n }, (_, i) => {
            const k = i - (s.n - 1) / 2
            return { id: `hand${i}`, x: (x + k * 0.2) * w, y: (y + Math.abs(k) * 0.05 + k * 0.02) * h }
          }), now)
        }
        if (t >= 1) { if (s.n) this.touch([], now); break }
      }
    }
    this.playing = null
    return true
  }

  async request(name) {
    if (this.mode !== 'trackpad') this.setMode('trackpad')
    this.lastInput = performance.now()
    await this.play(name)
    this.lastInput = performance.now()
  }

  async #run() {
    if (this.running || this.quiet.matches) return
    this.running = true
    const pause = ms => new Promise(r => setTimeout(r, ms))
    const order = ['move', 'tap', 'scroll', 'drag', 'space', 'control']
    for (let i = 0; this.onScreen; i = (i + 1) % order.length) {
      await pause(700)
      while (this.onScreen && (this.playing || this.mode === 'remote' || document.hidden || performance.now() - this.lastInput < 6000)) await pause(300)
      if (!this.onScreen) break
      if (i === 0) this.reset()
      await this.play(order[i])
    }
    this.running = false
  }
}
