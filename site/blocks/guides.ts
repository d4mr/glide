// Designed blocks for the guide pages. Every block body is one item per line, with fields split
// by ` | `. Fields are inline markdown, plus keycaps: ((cmd>c)) is Glide's "tap ⌘, then c" and
// ((opt+cmd+f5)) is keys held together on the Mac's own keyboard.
import { marked } from 'marked'
import type { Blocks } from '../pages.ts'

let n = 0
// ---------------------------------------------------------------- text and keycaps
const names: Record<string, [string, string]> = { cmd: ['⌘', 'Command'], opt: ['⌥', 'Option'], ctrl: ['⌃', 'Control'], shift: ['⇧', 'Shift'], left: ['←', 'Left arrow'], right: ['→', 'Right arrow'], arrow: ['← →', 'an arrow'], plus: ['=', 'equals'], minus: ['-', 'minus'] }
const word: Record<string, string> = { space: 'space', tab: 'Tab', esc: 'Esc', return: 'Return', power: 'power', touch: 'Touch ID' }
const mods = ['cmd', 'opt', 'ctrl', 'shift']
const cap = (k: string, held: boolean) => {
  if (!names[k]) return `<kbd${k === 'space' ? ' class="spacebar"' : ''}>${word[k] ?? k.toUpperCase()}</kbd>`
  const [sym, name] = names[k], mod = mods.includes(k)
  return held && mod ? `<kbd class="named"><i aria-hidden="true">${sym}</i>${name}</kbd>` : `<kbd${mod ? ' class="lit"' : ''}><span aria-hidden="true">${sym}</span><span class="vh">${name}</span></kbd>`
}
const capsHtml = (s: string) => { const held = s.includes('+'); return `<span class="combo">${s.split(held ? '+' : '>').map(k => cap(k, held)).join(held ? '<span class="vh"> and </span>' : '<em>then</em>')}</span>` }
const capsText = (s: string) => s.includes('+') ? s.split('+').map(k => names[k]?.[1] ?? word[k] ?? k.toUpperCase()).join('-') : s.split('>').map(k => k === 'arrow' ? 'an arrow' : names[k]?.[0] ?? word[k] ?? k.toUpperCase()).join(' then ')
const md = (s = '') => (marked.parseInline(s.replace(/\(\(([^)]+)\)\)/g, (_, k) => capsHtml(k)), { async: false }))
const txt = (s = '') => s.replaceAll(' ;; ', '. ').replace(/\(\(([^)]+)\)\)/g, (_, k) => capsText(k))
/** Words, or several short lines split by ` ;; `. */
const lines = (s = '') => s.split(' ;; ').map(l => `<span class="ln">${md(l)}</span>`).join('')
const rows = (body: string) => body.trim().split('\n').map(l => l.split(/ \|(?= )/).map(f => f.trim()))
const dot = (s: string) => /[.?!]$/.test(s) ? s : `${s}.`
/** A title and its explanation as one markdown list item. */
const item = (t: string, b = '', mark = '-') => `${mark} **${txt(dot(t))}** ${b && txt(dot(b))}`.trim()


// ---------------------------------------------------------------- the app's dot field
// The same light as src/field.js (and the app): a finger heats the dots near it, they cool
// slowly, and a tap sends out a ring. Run here once, then written out as plain dots.
type Finger = { at: (t: number) => [number, number], from: number, to: number, hue: number }
type Touch = { fingers: Finger[], taps?: [t: number, x: number, y: number, hue: number][], end: number, from?: number }
const HUES = [[.36, .72, 1], [1, .44, .74], [1, .74, .34]], SPACING = 2.6, PPM = 4, COLS = 18, ROWS = 22
const field = (touch: Touch, frames: number) => {
  const heat = new Float32Array(COLS * ROWS * 3), out: string[] = [], dt = 1 / 240, stops = Array.from({ length: frames }, (_, i) => (touch.from ?? 0) + (touch.end - (touch.from ?? 0)) * (i + 1) / frames)
  const rise = 1 - Math.exp(-dt / .04), fall = 1 - Math.exp(-dt / .55)
  for (let t = 0; out.length < frames; t += dt) {
    const on = touch.fingers.filter(f => t >= f.from && t <= f.to).map(f => { const [x, y] = f.at(t), [a, b] = f.at(t - dt), fast = Math.min(Math.hypot(x - a, y - b) / dt / 160, 1); return { x, y, glow: (6 + 2.5 * fast) ** 2, light: .9 + .3 * fast, c: HUES[f.hue] } })
    const rings = (touch.taps ?? []).filter(([b]) => t >= b && t - b <= .8).map(([b, x, y, h]) => { const left = 1 - (t - b) / .8; return { x, y, r: 2 + 57.6 * .42 * (1 - left * left), amp: .8 * left * left, c: HUES[h] } })
    for (let j = 0; j < ROWS; j++) for (let i = 0; i < COLS; i++) {
      const x = (i + .5) * SPACING, y = (j + .5) * SPACING, k = (j * COLS + i) * 3
      for (let c = 0; c < 3; c++) {
        let want = 0
        for (const f of on) want += Math.exp(-((x - f.x) ** 2 + (y - f.y) ** 2) / f.glow) * f.light * f.c[c]
        for (const r of rings) { const band = (Math.hypot(x - r.x, y - r.y) - r.r) / 2.400; want += Math.exp(-band * band) * r.amp * r.c[c] * .8 }
        heat[k + c] += (want - heat[k + c]) * (want > heat[k + c] ? rise : fall)
      }
    }
    if (t >= stops[out.length]) {
      const inks = new Map<string, string>()
      for (let j = 0; j < ROWS; j++) for (let i = 0; i < COLS; i++) {
        const k = (j * COLS + i) * 3, h = [heat[k], heat[k + 1], heat[k + 2]], peak = Math.max(...h), lit = Math.min(1, Math.round(peak * 1.500 * 7) / 7)
        if (lit < .14) continue
        const mix = Math.min(lit * 1.800, 1) * (1 - .6 * lit * lit), ink = h.map(v => Math.min(15, Math.round((1 + (v / peak - 1) * mix) * 7.5) * 2).toString(16)).join('')
        const key = `stroke="#${ink}" stroke-width="${(2.300 * (.25 + .29 * lit) * PPM).toFixed(1)}" opacity="${(.17 + .83 * lit).toFixed(2)}"`
        inks.set(key, (inks.get(key) ?? '') + `M${Math.round((i + .5) * SPACING * PPM)} ${Math.round((j + .5) * SPACING * PPM)}h0`)
      }
      out.push([...inks].map(([k, d]) => `<path ${k} d="${d}"/>`).join(''))
    }
  }
  return out
}
const ease = (t: number, T: number) => { const u = Math.min(1, Math.max(0, t / T)); return u * u * (3 - 2 * u) }
const stroke = (x: number, y: number, dx: number, dy: number, hue: number, T = .6, from = 0): Finger => ({ at: t => [x + dx * ease(t - from, T), y + dy * ease(t - from, T)], from, to: from + T, hue })
const press = (x: number, y: number, hue: number, from = 0): Finger => ({ at: () => [x, y], from, to: from + .13, hue })
const tapping = (k: number): Touch => ({ fingers: Array.from({ length: k }, (_, i) => press(23.4, 28.6, 0, i * .26)), taps: Array.from({ length: k }, (_, i) => [i * .26 + .13, 23.4, 28.600, 0]), end: (k - 1) * .26 + .23 })
const three = (dx: number, dy: number): Finger[] => [0, 1, 2].map(i => dx ? stroke(23.4 - dx / 2 + [0, 3, 0][i], 18 + i * 11, dx, 0, i) : stroke(12 + i * 11.400, 28.6 - dy / 2 - [0, 5, 1][i], 0, dy, i))

// ---------------------------------------------------------------- the Mac, as it really looks, 285 x 230
const T = (x: number, y: number, s: string, size = 11, c = '#2a2a32', w = 400, a = 'start', more = '') => `<text x="${x}" y="${y}" font-size="${size}" font-weight="${w}" fill="${c}" text-anchor="${a}" ${more}>${s}</text>`
const R = (x: number, y: number, w: number, h: number, r: number, c: string, more = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" ${more}/>`
const at = (x: number, y: number, s: string, k = 1) => `<g transform="translate(${x} ${y})${k === 1 ? '' : ` scale(${k})`}">${s}</g>`
const line = (d: string, c: string, w: number) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`
const SEL = '#b5d6fe', BLUE = '#1f6bff', GREY = '#5a5a66'
const cursor = (x: number, y: number) => `<path class="sh" transform="translate(${x} ${y}) scale(1.150)" d="M0 0v15.200l3.700-3.500 2.400 5.700 2.600-1.100-2.400-5.600h5z" fill="#000" stroke="#fff" stroke-width="1.300" stroke-linejoin="round"/>`
const lights = [['#ff5f57', 14], ['#febc2e', 27], ['#28c840', 40]].map(([c, x]) => `<circle cx="${x}" cy="13" r="4" fill="${c}"/>`).join('')
const win = (x: number, y: number, w: number, h: number, title: string, inside: string, dark = false) => `<g class="sh" transform="translate(${x} ${y})">${R(0, 0, w, h, 10, dark ? '#14151d' : '#fff')}<path d="M0 26V10A10 10 0 0 1 10 0h${w - 20}a10 10 0 0 1 10 10v16z" fill="${dark ? '#2b2c36' : '#f5f5f8'}"/>${lights}${T(w / 2 + (w < 170 ? 14 : 0), 17, title, 11, dark ? '#d5d7e2' : '#2a2a32', 600, 'middle')}${inside}</g>`
const paper = (x: number, y: number, name: string, on = false) => at(x, y, (on ? R(-9, -7, 58, 64, 7, '#dcdce3') : '') + `<path class="sh" d="M2 0h24l12 12v36H2z" fill="#fff"/><path d="M26 0v12h12z" fill="#d9d9e2"/>${[18, 24, 30, 36].map((v, i) => R(9, v, [22, 19, 22, 13][i], 1.600, .8, '#c5c5d0')).join('')}` + (on ? R(20 - name.length * 3.200 - 5, 60, name.length * 6.400 + 10, 15, 4, BLUE) : '') + T(20, 71, name, 10.5, on ? '#fff' : '#2a2a32', 400, 'middle'))
const words = (x: number, y: number, ls: string[], c = GREY, gap = 16) => ls.map((l, i) => T(x, y + i * gap, l, 11, c)).join('')
const log = (w: number) => [['Throw', 'Fold', 'Distance'], ['1', 'Dart', '9.2 m'], ['2', 'Dart, wings up', '11.6 m'], ['3', 'Glider', '14.1 m'], ['4', 'Glider, clipped', '17.8 m'], ['5', 'Glider, clipped', '18.3 m']].map((r, i) => (i % 2 && i < 5 ? R(0, 26 + i * 19, w, 19, 0, '#f6f7fb') : '') + r.map((c, j) => T([12, 46, w - 12][j], 39 + i * 19, c, 10.5, i ? '#2a2a32' : '#8a8a95', 400, j === 2 ? 'end' : 'start')).join('')).join('')
const photo = (x: number, y: number, w: number, h: number) => `<image href="/img/glider-photo.webp" x="${x}" y="${y}" width="${w}" height="${h}" preserveAspectRatio="xMidYMid slice"/>`
const wall = (w = 285, x = 0) => `<image href="/img/wallpaper.webp" x="${x}" y="0" width="${w}" height="230" preserveAspectRatio="xMidYMid slice"/>`
const glideDoc = (w: number) => photo(0, 26, w, 62) + T(14, 108, 'How to fold a glider', 13, '#1c1c22', 700) + words(14, 126, ['One sheet, seven folds, no tape.', 'It won’t win a race, but it will', 'cross the room.'])
const term = (x: number, y: number) => win(x, y, 250, 150, 'Terminal', ['~ log stream --level info', '  --predicate \'subsystem ==', '  "com.d4mr.glide.mac"\'', 'Filtering the log data'].map((l, i) => `<text x="12" y="${46 + i * 17}" font-size="10" class="mono" fill="${i === 3 ? '#8d92a8' : '#e6e9f7'}">${l.replace(/ /g, '&#160;')}</text>`).join(''), true)
const go = (x: number, y: number, s: string) => `<g class="go" style="--x:${x}px;--y:${y}px">${s}</g>`
const show = (s: string) => `<g class="show">${s}</g>`
const clip = (x: number, y: number, w: number, h: number, s: string) => `<svg x="${x}" y="${y}" width="${w}" height="${h}">${s}</svg>`

const gestures: Record<string, [Touch, () => string]> = {
  slide: [{ fingers: [stroke(12, 44, 23, -30, 0)], end: .6 }, () => wall() + win(24, 26, 320, 240, 'Paper gliders', paper(38, 50, 'Dart') + paper(118, 50, 'Glider') + paper(198, 50, 'Flight log') + paper(38, 140, 'Folds') + paper(118, 140, 'Wings')) + go(-118, 92, cursor(168, 98))],
  tap: [tapping(1), () => wall() + `<g class="sh">${R(48, 22, 190, 186, 16, '#f4f4f7')}</g>` + `<image class="round" href="/icon.svg" x="64" y="38" width="34" height="34"/>` + T(64, 94, 'Save changes to', 12, '#1c1c22', 700) + T(64, 109, '“Flight log”?', 12, '#1c1c22', 700) + R(64, 124, 158, 24, 12, BLUE) + show(R(64, 124, 158, 24, 12, '#0b47c4')) + T(143, 140, 'Save', 11.500, '#fff', 500, 'middle') + R(64, 153, 158, 20, 10, '#e2e2e8') + T(143, 167, 'Don’t Save', 11, '#2a2a32', 500, 'middle') + R(64, 178, 158, 20, 10, '#e2e2e8') + T(143, 192, 'Cancel', 11, '#2a2a32', 500, 'middle') + cursor(176, 136)],
  twice: [tapping(2), () => wall() + win(26, 28, 300, 230, 'How to fold a glider', T(22, 62, 'How to fold a glider', 17, '#1c1c22', 700) + show(R(126, 74.500, 31, 17, 2, SEL)) + T(22, 87, 'One sheet, seven', 12.5, GREY) + T(127, 87, 'folds, no tape. It won’t', 12.5, GREY) + words(22, 106, ['win a race, but it will cross the room.', '', '1.  Fold the sheet in half, long edge', '     to long edge, then open it again.', '2.  Bring both top corners in.'], GREY, 18)) + cursor(170, 118)],
  thrice: [tapping(3), () => wall() + win(26, 28, 300, 230, 'How to fold a glider', T(22, 62, 'How to fold a glider', 17, '#1c1c22', 700) + show(R(22, 75, 278, 55, 0, SEL)) + words(22, 88, ['One sheet, seven folds, no tape. It won’t', 'win a race, but it will cross the room and', 'land where you pointed it.', '', '1.  Fold the sheet in half, long edge', '     to long edge, then open it again.'], GREY, 18)) + cursor(150, 122)],
  drag: [{ fingers: [press(12, 43, 0), stroke(12, 43, 23, -28, 0, .6, .25)], taps: [[.08, 12, 43, 0]], end: .85 }, () => wall() + go(-64, 72, win(76, 24, 196, 142, 'Flight log', log(196)) + cursor(196, 34))],
  'two-tap': [{ fingers: [press(18, 30, 0), press(29, 26, 1)], taps: [[.08, 18, 30, 0], [.08, 29, 26, 1]], end: .2 }, () => wall() + win(-30, 26, 260, 240, 'Paper gliders', paper(62, 46, 'Glider', true) + paper(62, 140, 'Wings') + paper(142, 46, 'Dart') + paper(142, 140, 'Folds')) + show(`<g class="sh">${R(66, 92, 146, 128, 9, '#f6f6f9')}</g>` + R(71, 97, 136, 19, 5, BLUE) + ['Open', 'Get Info', 'Rename', 'Copy', 'Share…'].map((l, i) => T(80, 110.500 + i * 22 + (i > 2 ? 6 : 0), l, 11.500, i ? '#1c1c22' : '#fff')).join('') + R(80, 164, 118, 1, 0, '#d9d9e2')) + cursor(62, 90)],
  'two-slide': [{ fingers: [stroke(17, 45, 1, -30, 0), stroke(29, 42, 1, -30, 1)], end: .6 }, () => wall() + win(34, 22, 218, 230, 'Paper gliders', clip(0, 26, 218, 204, go(0, 96, photo(0, -96, 218, 92) + T(16, 16, 'How to fold a glider', 15, '#1c1c22', 700) + words(16, 36, ['One sheet, seven folds, no tape.', 'It won’t win a race, but it will', 'cross the room.', '', '1.  Fold the sheet in half, long', '     edge to long edge.', '2.  Bring both top corners in to', '     the crease.', '3.  Fold the slanted edges in.', '4.  Turn it over and fold it shut.', '5.  Fold each wing down.', '6.  Hold it near the nose.'], GREY, 17)) + go(0, -58, R(210, 74, 5, 62, 2.500, '#a9a9b4'))))],
  'two-side': [{ fingers: [stroke(9, 24, 28, 0, 0), stroke(9, 35, 28, -1, 1)], end: .6 }, () => wall() + `<g class="sh">${R(26, 26, 300, 240, 10, '#fff')}</g>` + clip(26, 60, 300, 200, T(18, 34, 'Paper gliders', 18, '#1c1c22', 700) + ['How to fold a glider', 'Flight log', 'Why wings bend up'].map((l, i) => T(18, 62 + i * 24, l, 12.500, BLUE) + R(18, 70 + i * 24, 264, .7, 0, '#e2e2ea')).join('') + `<g class="go" style="--x:-196px;--y:0px"><g class="sh">${R(196, 0, 300, 200, 0, '#fff')}</g>${T(212, 34, 'How to fold', 16, '#1c1c22', 700)}</g>`) + `<path d="M26 60V36a10 10 0 0 1 10-10h280v34z" fill="#f5f5f8"/>` + R(26, 59.500, 300, .7, 0, '#d9d9e2') + at(26, 30, lights) + line('M96 38l-5 5 5 5', '#2a2a32', 1.800) + line('M114 38l5 5-5 5', '#b5b5c0', 1.800) + R(136, 33, 160, 20, 7, '#e6e6ec') + T(202, 47, 'glide.d4mr.com', 11, '#2a2a32', 400, 'middle')],
  'three-up': [{ fingers: three(0, -30), end: .6 }, () => wall() + R(0, 0, 285, 230, 0, 'rgb(4 4 40 / .25)') + show(R(0, 0, 285, 50, 0, 'rgb(255 255 255 / .16)') + [60, 151].map((x, i) => clip(x, 8, 74, 34, wall(74) + (i ? R(12, 8, 40, 20, 2, '#14151d') : R(9, 7, 24, 18, 2, '#fff') + R(36, 10, 26, 18, 2, '#fff'))) + (i ? '' : R(x - 2, 6, 78, 38, 4, 'none', 'stroke="#fff" stroke-width="2"'))).join('')) + go(52, 30, at(18, 66, win(0, 0, 200, 160, 'Paper gliders', glideDoc(200)), .58)) + go(-46, 26, at(150, 70, win(0, 0, 206, 142, 'Flight log', log(206)), .58)) + go(20, -28, at(60, 172, term(0, 0), .5)) + go(-52, -34, at(200, 168, win(0, 0, 130, 100, 'Folds', words(14, 46, ['Dart', 'Glider', 'Wings up'])), .5))],
  'three-down': [{ fingers: three(0, 30), end: .6 }, () => wall() + R(0, 0, 285, 230, 0, 'rgb(4 4 40 / .45)') + go(50, 6, at(16, 52, win(0, 0, 200, 176, 'Paper gliders', glideDoc(200)), .62)) + go(-56, 10, at(152, 28, win(0, 0, 190, 142, 'Flight log', log(190)), .62)) + go(-40, -44, at(158, 142, win(0, 0, 176, 100, 'Folds', words(14, 46, ['Dart', 'Glider', 'Glider, wings up'])), .62)) + show(T(78, 176, 'Paper gliders', 10.500, '#fff', 500, 'middle') + T(211, 130, 'Flight log', 10.500, '#fff', 500, 'middle') + T(212, 219, 'Folds', 10.500, '#fff', 500, 'middle'))],
  'three-side': [{ fingers: three(-28, 0), end: .6 }, () => go(140, 0, wall(285, -305) + win(-292, 40, 190, 142, 'Flight log', log(190)) + R(-20, 0, 20, 230, 0, '#000') + wall(425) + term(28, 44))],
}
const FRAMES = 7
/** The dot field on the left, the Mac on the right. Still, it shows how the gesture ends. */
const gesture = (name: string, moving = false) => {
  if (!gestures[name]) throw new Error(`guides: no gesture ${name}`)
  const [touch, screen] = gestures[name], id = `g${n++}`, all = field(touch, moving ? FRAMES : 1)
  return `<svg class="ges" viewBox="0 0 484 230" aria-hidden="true"><defs><pattern id="${id}p" width="10.400" height="10.400" patternUnits="userSpaceOnUse"><circle cx="5.200" cy="5.200" r="1" fill="#fff" opacity=".17"/></pattern><filter id="${id}f" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feGaussianBlur stdDeviation="3.800"/><feColorMatrix values="1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 2.600 0"/><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter><clipPath id="${id}c"><rect width="285" height="230" rx="14"/></clipPath></defs>`
    + `<rect x=".5" y=".5" width="186.200" height="229" rx="14" fill="#131314" stroke="#fff" stroke-opacity=".15"/><rect width="187.200" height="228.800" fill="url(#${id}p)"/><g class="dots" fill="none" stroke-linecap="round">${all.map((f, i) => `<g filter="url(#${id}f)"${i < all.length - 1 ? ` class="f" style="--i:${i}"` : moving ? ` class="f last" style="--i:${i}"` : ''}>${f}</g>`).join('')}</g>`
    + `<g transform="translate(199 0)"><g clip-path="url(#${id}c)">${screen()}</g></g></svg>`
}

// ---------------------------------------------------------------- pieces of the apps' own interface, in HTML
const g = (d: string, cls = '') => `<svg class="g ${cls}" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`
const p = (d: string) => `<path d="${d}"/>`
const paths: Record<string, string> = {
  menubar: p('M3 6h18v12H3zM3 10h18'), phone: p('M8 3h8a1.500 1.500 0 0 1 1.500 1.500v15A1.500 1.500 0 0 1 16 21H8a1.500 1.500 0 0 1-1.500-1.500v-15A1.500 1.500 0 0 1 8 3zM11 18h2'), wifi: p('M3 9.500a13 13 0 0 1 18 0M6.500 13.200a8 8 0 0 1 11 0M10 16.800a3 3 0 0 1 4 0'), shield: p('M12 3l7.500 2.800v5.400c0 4.800-3.200 8-7.500 9.800-4.300-1.800-7.500-5-7.500-9.800V5.800z'), lock: p('M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3'), moon: p('M20 14.500A8.500 8.500 0 1 1 9.500 4 7 7 0 0 0 20 14.500z'),
  mouse: p('M12 3a5 5 0 0 1 5 5v8a5 5 0 0 1-10 0V8a5 5 0 0 1 5-5zM12 7v3'), bolt: p('M13 3L5.500 13.500H11L10 21l7.500-10.500H12z'), hand: p('M7.500 13V7a1.500 1.500 0 0 1 3 0V5a1.500 1.500 0 0 1 3 0v2a1.500 1.500 0 0 1 3 0v7c0 4-2 6.500-5 6.500-2.500 0-4-1.200-5-3.500L5 13.500c.6-1.300 1.800-1.300 2.500-.5z'), restart: p('M19.500 12A7.500 7.500 0 1 1 17 6.400M17.500 3v4h-4'), drop: p('M12 3.500c3.500 4 5.500 6.800 5.500 9.700a5.500 5.500 0 0 1-11 0c0-2.900 2-5.700 5.500-9.700z'),
  warn: p('M12 4l9 16H3zM12 10v4.500M12 17.300v.1'), refresh: p('M19 12a7 7 0 1 1-2-4.900M17.500 3.500v4h-4'), back: p('M9.500 6.500v11L2.500 12zM21 6.500v11L13 12z'), link: p('M10 8.500H7.500a3.500 3.500 0 0 0 0 7H11a3.500 3.500 0 0 0 3.500-3.500M14 15.500h2.500a3.500 3.500 0 0 0 0-7H13A3.500 3.500 0 0 0 9.500 12'), chev: p('M9.500 6l6 6-6 6'), arrow: p('M4 12h15M13.500 6.500L19 12l-5.500 5.500'),
  tortoise: p('M4 15c0-4 3-7 6.500-7S17 11 17 15zM17 12.500c1-1.500 4-1.300 4 .5 0 1.300-1.500 2-4 2M6.500 15v2.500M14 15v2.500'), hare: p('M5 17c-1.500 0-2-1-1.500-2 1.500-3 5-4 8-3.500L9 5.500c2 0 4 2.500 5 5 3 .5 6 2 6 4 0 1.500-1.500 2-3.500 2H5z'),
}
const glyph = (name: string, cls = '') => { if (!paths[name]) throw new Error(`guides: no glyph ${name}`); return g(paths[name], cls) }
const sw = (on = true) => `<i class="sw${on ? ' on' : ''}"></i>`
const bar = (lit = true) => `<div class="m-bar"><span class="${lit ? 'lit' : ''}"><img src="/glider-white.svg" alt="" width="17" height="17"></span>${glyph('wifi')}<span>Fri 25 Dec</span><span>9:41</span></div>`
const head = `<div class="gp-head"><img src="/glider-white.svg" alt="" width="34" height="34"><div><b>Glide</b><small>Ready to pair</small></div><i class="ready"></i></div>`
const waiting = `<div class="gp-card gp-wait">${glyph('wifi')}<div><b>Waiting for devices</b><small>Other phones can join with the code</small></div></div>`
const code = `<div class="gp-card gp-code"><small>Pairing code</small>${glyph('refresh')}<b>407 193</b></div>`
const slider = (name: string, v: number) => `<div class="gp-speed"><small>${name}</small><div>${glyph('tortoise')}<i class="sl" style="--v:${v}%"></i>${glyph('hare')}</div></div>`
const prefs = `${slider('Pointer acceleration', 33)}${slider('Scroll speed', 26)}<p>Natural scrolling${sw()}</p><p><span>Motion smoothing<small>Evens out choppy Wi-Fi, adds a little delay</small></span>${sw(false)}</p>`
const panel = (inside: string, cls = '') => `<div class="gp ${cls}">${inside}</div>`
/** Rows as in System Settings. A row is [label, control, state]. */
const group = (rs: [string, string?, string?][], cls = '') => `<div class="set ${cls}">${rs.map(([l, c, s]) => `<p class="${s ?? ''}"><span>${l}</span>${c ?? ''}</p>`).join('')}</div>`
const chev = glyph('chev')
const app = `<img src="/icon.svg" alt="" width="26" height="26">`
/** A tight crop of a real screenshot: x, y, width and height on its 390 x 847 screen. */
const crop = (name: string, x: number, y: number, w: number, h: number, alt = '') => `<div class="cropped" style="aspect-ratio:${w}/${h}"><img src="/img/${name}.webp" alt="${alt}" width="660" height="1434" loading="lazy" style="width:${(39000 / w).toFixed(2)}%;left:${(-100 * x / w).toFixed(2)}%;top:${(-100 * y / h).toFixed(2)}%"></div>`

const shots: Record<string, [cls: string, html: () => string]> = {
  dmg: ['wall', () => `<div class="finder"><div class="tb"><i></i><i></i><i></i><b>Glide</b></div><div class="body"><figure><img src="/icon.svg" alt="" width="68" height="68">Glide</figure>${glyph('arrow')}<figure><svg viewBox="0 0 68 68" width="68" height="68"><path d="M5 19a5 5 0 0 1 5-5h15l6 6h27a5 5 0 0 1 5 5v5H5z" fill="#3e97e6"/><path d="M5 27h58v24a5 5 0 0 1-5 5H10a5 5 0 0 1-5-5z" fill="#6cbcf8"/></svg>Applications</figure></div></div>`],
  permit: ['', () => `<div class="alert">${`<img src="/icon.svg" alt="" width="46" height="46">`}<b>Glide<small>You can choose specific apps for this app to control instead.</small></b><span class="btn">Choose Apps</span><span class="btn go-blue">Override System Protections</span></div>`],
  appstore: ['ios', () => `<div class="store"><img src="/icon.svg" alt="" width="76" height="76"><div><b>Glide: Trackpad for Mac</b><small>Your iPhone, now a trackpad</small><span>Get</span></div></div>`],
  localnet: ['ios', () => `<div class="ios-alert"><b>“Glide” would like to find and connect to devices on your local network.</b><small>Glide finds your Mac on the local network, or directly when it’s close by, so your iPhone can control it as a trackpad.</small><div><span>Don’t Allow</span><span class="yes">Allow</span></div></div>`],
  pick: ['ios bleed', () => crop('find', 6, 338, 378, 300)],
  code: ['wall up', () => bar() + panel(head + code)],
  login: ['wall low', () => panel(`<p>Natural scrolling${sw()}</p><p><span>Motion smoothing<small>Evens out choppy Wi-Fi, adds a little delay</small></span>${sw(false)}</p><p class="hot">Open at login${sw()}</p><hr><footer><span>Check for Updates…</span><span>Quit Glide</span></footer>`)],
  nosleep: ['', () => group([['Prevent automatic sleeping when the display is off', sw(), 'hot'], ['Wake for network access', sw()], ['Start up automatically after a power failure', sw(false)]])],
  sharing: ['', () => group([['Screen Sharing', sw(), 'hot'], ['File Sharing', sw(false)], ['Printer Sharing', sw(false)], ['Remote Login', sw(false)]])],
  privacy: ['', () => group([['General', chev], ['Accessibility', chev], ['Privacy &amp; Security', chev, 'pick'], ['Desktop &amp; Dock', chev]])],
  plist: ['', () => group([['Files &amp; Folders', chev], ['Screen &amp; System Audio Recording', chev], ['System &amp; App Protection Override', chev, 'pick'], ['Input Monitoring', chev]])],
  minus: ['', () => `<div class="set">${`<p><span>${app}Glide</span>${sw()}</p><p class="pick"><span><i class="blank"></i>An app you don’t use</span>${sw()}</p>`}<p class="pmrow"><span class="pm"><b>+</b><b class="hot">−</b></span></p></div>`],
  hotspot: ['ios', () => group([['Allow Others to Join', sw(), 'hot'], ['Wi-Fi Password', `<em>••••••••</em>${chev}`]], 'big')],
  joinwifi: ['wall', () => `<div class="wifi-menu"><p><b>Wi-Fi</b>${sw()}</p><hr><small>Personal Hotspot</small><p class="pick"><span>${glyph('link')}Your iPhone</span></p><small>Other Networks</small><p><span>${glyph('wifi')}Hotel Guest</span>${glyph('lock')}</p></div>`],
  wifion: ['ios', () => group([['Wi-Fi', sw(), 'hot'], ['<em>Not connected to a network</em>']], 'big')],
  clickglider: ['wall up', () => bar() + panel(head + waiting + code)],
}
const shot = (name: string) => { if (!shots[name]) throw new Error(`guides: no shot ${name}`); const [cls, html] = shots[name]; return `<div class="shot ${cls}" aria-hidden="true">${html()}</div>` }

const states: Record<string, [string, string]> = { yes: ['Yes', p('M5 12.500l4.500 4.500L19 7')], no: ['No', p('M6.500 6.500l11 11M17.500 6.500l-11 11')], partly: ['Partly', p('M5.500 12h13')] }
const crops: Record<string, () => string> = {
  field: () => crop('spaces', 24, 384, 342, 170), top: () => crop('spaces', 6, 54, 378, 104), tabs: () => crop('remote', 6, 54, 378, 104), buttons: () => crop('spaces', 6, 738, 378, 104), media: () => crop('remote', 6, 380, 378, 188),
  row: () => `<div class="cropped flat" style="aspect-ratio:342/170"><div class="keyrow">${['⌘', '⌥', '⌃', '⇧', 'esc'].map((k, i) => `<kbd${i ? '' : ' class="lit"'}>${k}</kbd>`).join('')}</div></div>`,
}

// The part of a Mac keyboard that Mouse Keys uses, as keycaps.
const deck = () => {
  const lit: Record<string, string> = { 7: 'move ↖', 8: 'move ↑', 9: 'move ↗', U: 'move ←', O: 'move →', J: 'move ↙', K: 'move ↓', L: 'move ↘', I: 'click', M: 'hold', '.': 'let' }
  return [['6', '7', '8', '9', '0', '-', '='], ['Y', 'U', 'I', 'O', 'P', '[', ']'], ['H', 'J', 'K', 'L', ';', '’', 'return'], ['N', 'M', ',', '.', '/', 'shift']].map(r => `<div>${r.map(k => { const [cls, way] = (lit[k] ?? '').split(' '); return `<kbd class="${cls}${k.length > 1 ? ' wide' : ''}">${k}${way ? `<i>${way}</i>` : ''}</kbd>` }).join('')}</div>`).join('')
}

const list = (r: string[][]) => r.map(([, t, b]) => item(t, b)).join('\n')
const title = (icon: string, t: string) => `${icon === '-' ? '' : glyph(icon)}${md(t)}`

export const blocks: Blocks = {
  /** screenshot | title | text. Numbered steps, each with the piece of interface you will see. */
  steps: body => { const r = rows(body); return {
    html: `<ol class="howto n${r.length}">${r.map(([s, t, b], i) => `<li>${s === '-' ? '' : shot(s)}<h3><span class="num" aria-hidden="true">${i + 1}</span>${md(t)}</h3><p>${md(b)}</p></li>`).join('')}</ol>`,
    text: r.map(([, t, b], i) => item(t, b, `${i + 1}.`)).join('\n') } },
  /** title | line ;; line. Numbered steps done with the keyboard. */
  keysteps: body => { const r = rows(body); return { html: `<ol class="keysteps">${r.map(([t, b], i) => `<li><h3><span class="num" aria-hidden="true">${i + 1}</span>${md(t)}</h3><p>${lines(b)}</p></li>`).join('')}</ol>`, text: r.map(([t, b], i) => item(t, b, `${i + 1}.`)).join('\n') } },
  /** `# Group`, then gesture | what you do | what the Mac does. The first of a group is large. */
  gallery: body => { const groups = body.trim().split(/^# /m).slice(1).map(x => { const [name, ...l] = x.trim().split('\n'); return { name, r: rows(l.join('\n')) } }); return {
    html: `<div class="gallery"><label class="still"><input type="checkbox"> Pause the animations</label>${groups.map(({ name, r }) => `<section><h3>${name}</h3><ul>${r.map(([k, t, b]) => `<li>${gesture(k, true)}<div><h4>${md(t)}</h4><p>${md(b)}</p></div></li>`).join('')}</ul></section>`).join('')}</div>`,
    text: groups.map(({ name, r }) => `### ${name}\n\n${list(r)}`).join('\n\n') } },
  /** The same, small and still. */
  fingers: body => { const r = rows(body); return { html: `<ul class="fingers n${r.length}">${r.map(([k, t, b]) => `<li><div class="pane">${gesture(k)}</div><p><b>${md(t)}</b> ${md(b)}</p></li>`).join('')}</ul>`, text: list(r) } },
  /** ((keys)) | what they do. */
  keys: body => { const r = rows(body); return { html: `<ul class="shortcuts n${r.length}">${r.map(([k, t]) => `<li><span class="caps">${md(k)}</span><span>${md(t)}</span></li>`).join('')}</ul>`, text: r.map(([k, t]) => `- ${txt(k)}: ${txt(t)}`).join('\n') } },
  /** The row above Glide's keyboard. */
  keyrow: () => ({ html: `<ul class="keyrow">${[['⌘', 'Command'], ['⌥', 'Option'], ['⌃', 'Control'], ['⇧', 'Shift'], ['esc', 'Esc'], ['⇥', 'Tab'], ['←', 'Left'], ['↑', 'Up'], ['↓', 'Down'], ['→', 'Right'], ['⌦', 'Forward delete']].map(([k, t], i) => `<li><kbd${i ? '' : ' class="lit"'}><span aria-hidden="true">${k}</span><span class="vh">${t}</span></kbd></li>`).join('')}</ul>`, text: '⌘ ⌥ ⌃ ⇧, Esc, Tab, the four arrows and forward delete.' }),
  /** player | play or pause | skip | full screen. */
  players: body => { const r = rows(body), heads = ['Play or pause', 'Skip', 'Full screen']; return {
    html: `<div class="players">${r.map(([name, ...ks]) => `<section><h3>${md(name)}</h3><dl>${ks.map((k, i) => `<div><dt>${heads[i]}</dt><dd>${lines(k)}</dd></div>`).join('')}</dl></section>`).join('')}</div>`,
    text: r.map(([name, ...ks]) => `- **${name}.** ${ks.map((k, i) => `${heads[i]}: ${txt(k.replace(' ;; ', ', '))}`).join('. ')}.`).join('\n') } },
  /** Mouse Keys. class | keys | what they do. */
  mousekeys: body => { const r = rows(body); return { html: `<div class="mousekeys"><div class="deck" aria-hidden="true">${deck()}</div><ul>${r.map(([c, k, t]) => `<li class="${c}"><span class="caps">${k.split(' ').map(x => `<kbd>${x}</kbd>`).join('')}</span><span>${md(t)}</span></li>`).join('')}</ul></div>`, text: r.map(([, k, t]) => `- ${k}: ${t}`).join('\n') } },
  /** name | what it does | yes, no or partly | the verdict in words. */
  verdicts: body => { const r = rows(body); return {
    html: `<ul class="verdicts">${r.map(([t, b, s, v]) => `<li><div class="what"><h3>${md(t)}</h3>${b ? `<p>${md(b)}</p>` : ''}</div><p class="verdict ${s}">${g(states[s][1])}<b>${states[s][0]}</b><span>${md(v)}</span></p></li>`).join('')}</ul>`,
    text: r.map(([t, b, s, v]) => `- **${txt(t)}:** ${b ? `${txt(dot(b))} ` : ''}${states[s][0]}. ${txt(v)}`.trim()).join('\n') } },
  /** glyph or - | title | text. Short points set as type, in columns. */
  points: body => { const r = rows(body); return { html: `<ul class="points n${r.length}">${r.map(([i, t, b]) => `<li><h3>${title(i, t)}</h3>${b ? `<p>${md(b)}</p>` : ''}</li>`).join('')}</ul>`, text: list(r) } },
  /** glyph | question | where to look | text. Numbered checks. */
  checks: body => { const r = rows(body); return {
    html: `<ol class="fixes">${r.map(([i, t, w, b], x) => `<li><span class="num" aria-hidden="true">${x + 1}</span><h3>${title(i, t)}</h3><div>${w ? `<p class="where">${md(w)}</p>` : ''}<p>${md(b)}</p></div></li>`).join('')}</ol>`,
    text: r.map(([, t, w, b], x) => item(t, `${w ? `${txt(dot(w))} ` : ''}${b}`, `${x + 1}.`)).join('\n') } },
  /** question | answer | detail. */
  answers: body => { const r = rows(body); return { html: `<ul class="answers">${r.map(([q, a, d]) => `<li><h3>${md(q)}</h3><p>${g(states.yes[1])}<b>${md(a)}</b><span>${md(d)}</span></p></li>`).join('')}</ul>`, text: r.map(([q, a, d]) => `- **${q}** ${a} ${txt(d)}`).join('\n') } },
  /** title | text. What something can't do, always in the same amber panel. */
  limits: body => { const r = rows(body); return { html: `<ul class="limits n${r.length}">${r.map(([t, b]) => `<li><h3>${md(t)}</h3>${b ? `<p>${lines(b)}</p>` : ''}</li>`).join('')}</ul>`, text: r.map(([t, b]) => item(t, b)).join('\n') } },
  /** title | text. The swollen battery warning. */
  battery: body => { const [[t, b]] = rows(body); return { html: `<div class="danger" role="note">${glyph('warn')}<div><h3>${md(t)}</h3><p>${md(b)}</p></div></div>`, text: `**${t}** ${b}` } },
  /** version | name. The last one is current. */
  names: body => { const r = rows(body); return { html: `<ol class="names">${r.map(([v, t]) => `<li><span class="ver">${v}</span><b>${md(t)}</b></li>`).join('')}</ol>`, text: r.map(([v, t]) => `- ${v}: **${t}**`).join('\n') } },
  /** The permission dialog, beside: title | text | flag. */
  dialog: body => { const r = rows(body); return { html: `<div class="split">${shot('permit')}<ul>${r.map(([t, b, flag]) => `<li${flag ? ' class="best"' : ''}><h3>${md(t)}</h3><p>${md(b)}</p>${flag ? `<p class="flag">${g(states.yes[1])}${md(flag)}</p>` : ''}</li>`).join('')}</ul></div>`, text: r.map(([t, b, flag]) => item(t, `${b}${flag ? ` ${dot(flag)}` : ''}`)).join('\n') } },
  /** label | value. */
  facts: body => { const r = rows(body); return { html: `<dl class="facts">${r.map(([k, v]) => `<div><dt>${k}</dt><dd>${md(v)}</dd></div>`).join('')}</dl>`, text: r.map(([k, v]) => `- ${k}: ${txt(v)}`).join('\n') } },
  /** crop | title | text. Real pieces of the iPhone app, with what they do. */
  crops: body => { const r = rows(body); return { html: `<ul class="crops">${r.map(([c, t, b]) => `<li><div aria-hidden="true">${crops[c]()}</div><h3>${md(t)}</h3><p>${md(b)}</p></li>`).join('')}</ul>`, text: list(r) } },
  /** The app's Remote tab, beside: title | text. */
  remote: body => { const r = rows(body); return { html: `<div class="split">${crop('remote', 0, 156, 390, 404, 'Glide’s Remote tab: the track that’s playing, then back, pause and skip, then volume down, mute and volume up')}<ul>${r.map(([t, b]) => `<li><h3>${md(t)}</h3><p>${md(b)}</p></li>`).join('')}</ul></div>`, text: r.map(([t, b]) => item(t, b)).join('\n') } },
  /** Glide's settings on the Mac, beside: title | text. */
  tuning: body => { const r = rows(body); return { html: `<div class="split"><div class="shot wall" aria-hidden="true">${panel(prefs)}</div><ul>${r.map(([t, b]) => `<li><h3>${md(t)}</h3><p>${md(b)}</p></li>`).join('')}</ul></div>`, text: r.map(([t, b]) => item(t, b)).join('\n') } },
}
