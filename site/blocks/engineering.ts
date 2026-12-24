// Figures for the engineering articles: thin lines, real axes, labels in place. Each is drawn
// twice from the same numbers, once for a wide column and once for a phone, so type never shrinks;
// engineering.css shows the right one. Charts are computed from the published curve and the
// constants in Glide's source. Anything schematic says "illustration" in its caption.
import type { Blocks } from '../pages.ts'
import { at, bends, curves, gain, plot, route, speed, trace } from '../src/engineering.js'

const WIDE = 824, SLIM = 330
const C = '#6ed1ff', P = '#ff70bd', A = '#ffbd57', W = '#fff', SOFT = '#a9abba', DIM = '#62646f', PAGE = '#0d0d10'
const SCRIPT = '<script type="module" src="/src/engineering.js"></script>'
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
const range = (n: number) => Array.from({ length: n }, (_, i) => i)
const r = (n: number) => +n.toFixed(1)

type Drawing = (slim: boolean, w: number) => [height: number, body: string]
const svg = (alt: string, draw: Drawing) => [false, true].map(slim => {
  const w = slim ? SLIM : WIDE, [h, body] = draw(slim, w)
  return `<svg class="${slim ? 'slim' : 'broad'}" viewBox="0 0 ${w} ${r(h)}" role="img" aria-label="${esc(alt)}">${body}</svg>`
}).join('')
const figure = (title: string, body: string, caption: string, data = '') => `<figure class="fig"${data}><p class="title">${title}</p>${body}<figcaption>${caption}</figcaption></figure>`

type Say = { a?: 'middle' | 'end', c?: string, b?: 1, mono?: 1, halo?: 1, s?: number }
const say = (x: number, y: number, s: string | number, o: Say = {}) => `<text x="${r(x)}" y="${r(y)}"${o.a ? ` text-anchor="${o.a}"` : ''}${o.c ? ` fill="${o.c}"` : ''}${o.b || o.mono || o.halo ? ` class="${[o.b && 'b', o.mono && 'mono', o.halo && 'halo'].filter(Boolean).join(' ')}"` : ''}${o.s ? ` font-size="${o.s}"` : ''}>${s}</text>`
const line = (x1: number, y1: number, x2: number, y2: number, c = W, w = 1.5, more = '') => `<path d="M${r(x1)} ${r(y1)}L${r(x2)} ${r(y2)}" stroke="${c}" stroke-width="${w}" ${more}/>`
const rule = (x1: number, y1: number, x2: number, y2: number, o = .14) => line(x1, y1, x2, y2, W, 1, `opacity="${o}"`)
const dots = 'stroke-dasharray="1 5" stroke-linecap="round"'
const dot = (x: number, y: number, rad: number, c: string, more = '') => `<circle cx="${r(x)}" cy="${r(y)}" r="${rad}" fill="${c}" ${more}/>`
const ring = (x: number, y: number, rad: number, c: string) => dot(x, y, rad, PAGE, `stroke="${c}" stroke-width="1.5"`)
const cross = (x: number, y: number, c = W, s = 5) => `<path d="M${r(x - s)} ${r(y - s)}l${s * 2} ${s * 2}m0 ${-s * 2}l${-s * 2} ${s * 2}" stroke="${c}" stroke-width="1.8"/>`
/** An arrowhead whose point is at (x, y). `turn` 0 points right, 90 down. */
const head = (x: number, y: number, c = W, turn = 0) => `<path transform="translate(${r(x)} ${r(y)}) rotate(${turn})" d="M-7-4L0 0l-7 4" stroke="${c}" stroke-width="1.5"/>`
const curve = (n: number, f: (i: number) => [number, number]) => 'M' + range(n + 1).map(i => f(i).map(r).join(' ')).join('L')
const stroke = (d: string, c: string, w = 2, more = '') => `<path d="${d}" stroke="${c}" stroke-width="${w}" stroke-linejoin="round" ${more}/>`

/** Where the pointer is at every 60 Hz frame of a stroke, and one marker that replays it. */
type Lane = { name: string, note: string, c: string, keys: [number, number][] }
const replay = (alt: string, lanes: Lane[], ms: number) => `<div class="replays">${svg(alt, (slim, w) => {
  const h = slim ? 88 : 92
  return [h * lanes.length - (lanes.at(-1)!.name === 'TCP' ? 18 : 36), lanes.map((l, i) => {
    const y = i * h + 40, seen = range(Math.floor(ms / 16.667) + 1).map(f => at(l.keys, f * 16.667)), still = new Map<number, number>()
    for (const p of seen) still.set(p, (still.get(p) ?? 0) + 1)
    const longest = [...still].filter(([p, n]) => p > 0 && p < l.keys.at(-1)![1] && n >= 4)
    return say(0, y - 22, `<tspan class="b">${l.name}</tspan><tspan fill="${SOFT}" dx="10">${l.note}</tspan>`) + rule(0, y, w, y)
      + [...still.keys()].map(p => ring(route(p, w), y, slim ? 3 : 3.5, l.c)).join('')
      + longest.map(([p, n]) => say(route(p, w), y + 24, `still for ${n} frames`, { a: 'middle', c: SOFT })).join('')
      + `<circle class="runner" r="${slim ? 6 : 7}" cy="${y}" cx="${r(route(l.keys.at(-1)![1], w))}" fill="${l.c}" data-w="${w}" data-keys="${esc(JSON.stringify(l.keys.map(([t, p]) => [r(t), +p.toFixed(4)])))}"/>`
  }).join('')]
})}</div>`

const names = ['Slowest', 'Default', 'Index 1.0', 'Index 3.0'], picks = [0, 3, 5, 9], speeds = [10, 25, 50, 100, 200, 400, 600]

// ---------- Syntax colours -------------------------------------------------------------------
const words: Record<string, string> = {
  swift: 'import|func|let|var|struct|return|if|else|in|true|false|nil|guard',
  js: 'const|let|try|catch|return|true|false',
  bash: 'log|ioreg|grep|osascript',
}
const paint = (code: string, lang: string) => {
  const token = new RegExp(`(?<rem>${lang === 'bash' ? '#' : '\\/\\/'}.*)|(?<str>"[^"\\n]*"|'[^'\\n]*')|(?<key>\\b(?:${words[lang]})\\b)|(?<num>\\b(?:0x[0-9A-F]+|\\d[\\d.]*)\\b)|(?<type>\\b[A-Z]\\w+)|(?<call>\\b[a-z]\\w*(?=\\())`, 'g')
  let out = '', last = 0
  for (const m of code.matchAll(token)) {
    const kind = Object.keys(m.groups!).find(k => m.groups![k] !== undefined)
    out += esc(code.slice(last, m.index)) + `<i class="${kind}">${esc(m[0])}</i>`; last = m.index + m[0].length
  }
  // An entity for each blank line: a real one would end the HTML block, and would be collapsed.
  return (out + esc(code.slice(last))).replace(/\n(?=\n)/g, '\n&#10;').replace(/&#10;\n/g, '&#10;')
}
const labels: Record<string, string> = { swift: 'Swift', js: 'JavaScript for Automation', bash: 'Terminal' }

export const blocks: Blocks = {
  /** A fenced code block, coloured at build time, with a Copy button. */
  code: body => {
    const [, lang, code] = body.match(/^```(\w+)\n([\s\S]*?)\n```/)!
    return { text: body, html: `<div class="listing"><div class="lang"><span>${labels[lang]}</span></div><pre tabindex="0"><code>${paint(code, code.startsWith('osascript') ? 'js' : lang)}</code></pre></div>${SCRIPT}` }
  },

  // ---------- Acceleration curve -------------------------------------------------------------
  strokes: () => {
    const rows = [[10, 'Slow finger'], [100, 'Ordinary stroke'], [400, 'Fast flick']] as const
    const pts = (v: number) => Math.round(gain(3, v) * 10)
    return {
      text: `Default setting, 10 mm of finger travel: ${rows.map(([v, n]) => `${n.toLowerCase()} at ${v} mm/s moves the pointer ${pts(v)} points`).join('; ')}.`,
      html: figure('The same 10 mm of finger, at three speeds', svg(`Ten millimetres of finger moves the pointer ${rows.map(([v]) => `${pts(v)} points at ${v} mm/s`).join(', ')}.`, (slim, w) => {
        const x0 = slim ? 1 : 210, x1 = w - 12, X = (p: number) => x0 + p / 300 * (x1 - x0), row = slim ? 62 : 56, top = slim ? 36 : 26, base = top + row * 3 - (slim ? 30 : 18)
        return [base + 52, [0, 100, 200, 300].map(p => rule(X(p), top - (slim ? 0 : 20), X(p), base, p ? .1 : .4) + say(X(p), base + 20, p, { a: p ? p === 300 && slim ? 'end' : 'middle' : slim ? undefined : 'middle', c: SOFT })).join('')
          + say((x0 + x1) / 2, base + 44, 'Pointer travel, points', { a: 'middle', c: SOFT })
          + rows.map(([v, n], i) => {
            const y = top + i * row, e = X(pts(v))
            return (slim ? say(0, y - 14, `<tspan class="b">${n}</tspan><tspan dx="8" fill="${SOFT}">${v} mm/s</tspan>`, { halo: 1 }) : say(0, y + 5, n, { b: 1 }) + say(190, y + 5, `${v} mm/s`, { a: 'end', c: SOFT }))
              + line(X(0), y, e, y, C, 2) + dot(e, y, 5, C) + say(slim && i === 2 ? e : e + 14, slim && i === 2 ? y - 14 : y + 6, pts(v), { b: 1, s: 19, halo: 1, a: slim && i === 2 ? 'middle' : undefined })
          }).join('')]
      }), 'Default tracking speed, calculated from the published curve.'),
    }
  },

  pieces: () => {
    const [b1, b2] = bends(3), top = 45000, max = 1200, flat = speed(0, 10) / 10
    return {
      text: `Chart of the default curve, pointer speed against finger speed: a polynomial below about 320 mm/s (x = 7.10), a straight line from there to about 820 mm/s (x = 18.0), and a square root above that. At 600 mm/s the pointer moves about ${Math.round(speed(3, 600) / 100) * 100} points a second.`,
      html: figure('One curve, three pieces', svg('Line chart of pointer speed against finger speed for the default curve. It bends upward as a polynomial until about 320 mm/s, runs straight until about 820 mm/s, then flattens as a square root.', (slim, w) => {
        const x0 = slim ? 30 : 52, x1 = w - 4, y0 = slim ? 62 : 76, y1 = slim ? 320 : 410
        const X = (v: number) => x0 + v / max * (x1 - x0), Y = (s: number) => y1 - s / top * (y1 - y0)
        const seg = (a: number, b: number, piece?: number) => curve(40, i => { const v = a + (b - a) * i / 40; return [X(v), Y(speed(3, v, piece))] })
        const parts = [[0, b1, C, 'Polynomial'], [b1, b2, A, 'Straight line'], [b2, max, P, 'Square root']] as [number, number, string, string][]
        return [y1 + 50, say(0, 14, 'Pointer speed, points per second', { c: SOFT }) + range(5).map(i => rule(x0, Y(i * 10000), x1, Y(i * 10000), i ? .1 : .4) + say(x0 - 8, Y(i * 10000) + 5, i ? `${i * 10}k` : 0, { a: 'end', c: SOFT })).join('')
          + [b1, b2].map(b => line(X(b), y0 - 26, X(b), y1, W, 1, 'opacity=".35"')).join('')
          + stroke(seg(b1, 520, 1), C, 1.5, dots) + stroke(seg(b2, max, 2), A, 1.5, dots)
          + line(X(0), Y(0), X(max), Y(flat * max), SOFT, 1.5, 'stroke-dasharray="5 5"') + say(X(max), Y(flat * max) + 20, 'no acceleration', { a: 'end', c: SOFT, halo: 1, s: slim ? 12 : 15 })
          + parts.map(([a, b, c, n]) => stroke(seg(a, b), c, 2.5) + say(X((a + b) / 2), y0 - 14, n, { a: 'middle', b: 1, c, s: slim ? 12.4 : 16 })).join('')
          + [b1, b2].map((b, i) => ring(X(b), Y(speed(3, b)), slim ? 4 : 5, W) + (slim ? '' : say(X(b) + 14, Y(speed(3, b)) + 20, `x = ${['7.10', '18.0'][i]}`, { c: SOFT, mono: 1, s: 13.5 }))).join('')
          + [0, 320, 600, 820, 1200].map(v => say(X(v), y1 + 22, v, { a: v ? v === max ? 'end' : 'middle' : undefined, c: SOFT })).join('') + say((x0 + x1) / 2, y1 + 44, 'Finger speed, mm/s', { a: 'middle', c: SOFT })]
      }), 'The default curve, index 0.6875. The dotted tails show where each piece would have gone if the next one hadn’t taken over.'),
    }
  },

  explore: () => {
    const table = `<table><thead><tr><th scope="col">Finger</th>${names.map(n => `<th scope="col">${n}</th>`).join('')}</tr></thead><tbody>${speeds.map(v => `<tr><th scope="row">${v} mm/s</th>${picks.map(c => `<td>${gain(c, v).toFixed(1)}</td>`).join('')}</tr>`).join('')}</tbody></table>`
    return {
      text: `Points the pointer travels per millimetre of finger travel:\n\n| Finger speed | Slowest setting | Default (0.6875) | Index 1.0 | Index 3.0 |\n| --- | --- | --- | --- | --- |\n${speeds.map(v => `| ${v} mm/s | ${picks.map(c => gain(c, v).toFixed(1)).join(' | ')} |`).join('\n')}`,
      html: figure('How far the pointer goes for each millimetre of finger', svg('Line chart of pointer points per millimetre against finger speed from 0 to 600 mm/s, for four tracking speeds. The slowest stays at 3.8. The default rises from 4.2 to 31.3, index 1.0 from 4.6 to 57.0 and index 3.0 from 6.7 to 156.7. The table below has every value.', (slim, w) => {
        const d = { x0: slim ? 30 : 48, x1: slim ? w - 6 : w - 104, y0: 34, y1: slim ? 330 : 400 }, p = plot(d), tone = [SOFT, C, A, P]
        return [d.y1 + 50, say(0, 14, 'Points per millimetre, doubling at each line', { c: SOFT }) + [4, 8, 16, 32, 64, 128].map(g => rule(d.x0, p.y(g), d.x1, p.y(g), .1) + say(d.x0 - 8, p.y(g) + 5, g, { a: 'end', c: SOFT })).join('') + rule(d.x0, d.y1, d.x1, d.y1, .4)
          + range(slim ? 4 : 7).map(i => { const v = i * (slim ? 200 : 100); return say(p.x(v), d.y1 + 22, v, { a: v === 600 && slim ? 'end' : 'middle', c: SOFT }) }).join('') + say((d.x0 + d.x1) / 2, d.y1 + 44, 'Finger speed, mm/s', { a: 'middle', c: SOFT })
          + picks.map((c, i) => stroke(trace(d, c), tone[i]) + speeds.map(v => ring(p.x(v), p.y(gain(c, v)), slim ? 2.4 : 3, tone[i])).join('')
            + (slim ? say(d.x1, p.y(gain(c, 600)) - 10, `<tspan class="b">${names[i]}</tspan> ${gain(c, 600).toFixed(1)}`, { a: 'end', c: tone[i], halo: 1 }) : say(d.x1 + 14, p.y(gain(c, 600)) - 1, names[i], { b: 1, c: tone[i] }) + say(d.x1 + 14, p.y(gain(c, 600)) + 17, gain(c, 600).toFixed(1), { c: SOFT }))).join('')
          + `<g class="live" data-plot="${esc(JSON.stringify(d))}"></g>`]
      }) + `<div class="explore" hidden><label><span>Tracking speed <output></output></span><input type="range" min="0" max="9" step="1" value="3"></label><label><span>Finger speed <output></output></span><input type="range" min="10" max="600" step="5" value="100"></label><p>10 mm moves the pointer <output class="big"></output> points</p></div>`
      + `<details><summary>All the numbers</summary><div class="scroll" tabindex="0">${table}</div></details>`,
      'Calculated from the published curves.') + SCRIPT,
    }
  },

  boost: () => {
    const pairs = [[10, 20], [50, 100]]
    return {
      text: `With the default factor of 2, a finger at 50 mm/s gets the gain the curve gives 100 mm/s: 9.4 points per millimetre instead of 6.5. At 10 mm/s the change is small, ${gain(3, 20).toFixed(1)} instead of 4.2.`,
      html: figure('Same finger, further along the curve', svg(`On the default curve, a finger at 50 mm/s would get 6.5 points per millimetre. Glide uses the value for 100 mm/s, 9.4. At 10 mm/s the step is smaller, from 4.2 to ${gain(3, 20).toFixed(1)}.`, (slim, w) => {
        const x0 = slim ? 26 : 48, x1 = w - 4, y0 = 44, y1 = slim ? 240 : 290, X = (v: number) => x0 + v / 130 * (x1 - x0), Y = (g: number) => y1 - g / 12 * (y1 - y0)
        return [y1 + 50, say(0, 14, 'Points per millimetre', { c: SOFT }) + [0, 4, 8, 12].map(g => rule(x0, Y(g), x1, Y(g), g ? .1 : .4) + say(x0 - 8, Y(g) + 5, g, { a: 'end', c: SOFT })).join('')
          + stroke(curve(60, i => { const v = Math.max(1, i * 130 / 60); return [X(v), Y(gain(3, v))] }), SOFT, 1.5)
          + pairs.map(([a, b], i) => { const ya = Y(gain(3, a)), yb = Y(gain(3, b)); return line(X(a), ya, X(a), yb + 6, C, 1.5) + head(X(a), yb + 3, C, -90) + line(X(a), yb, X(b), yb, C, 1, 'stroke-dasharray="3 4" opacity=".7"') + ring(X(a), ya, 4.5, W) + dot(X(a), yb, 4.5, C) + ring(X(b), yb, 3, SOFT)
            + say(X(a) + (i ? 0 : 12), ya + 24, gain(3, a).toFixed(1) + (i ? ' on a Mac trackpad' : ''), { b: 1, a: i && !slim ? 'middle' : undefined, halo: 1 }) + say(X(a), yb - 13, gain(3, b).toFixed(1) + (i ? ' on a phone' : ''), { b: 1, c: C, a: i ? 'middle' : undefined, halo: 1 }) }).join('')
          + [10, 50, 100].map(v => say(X(v), y1 + 22, v, { a: 'middle', c: SOFT })).join('') + say((x0 + x1) / 2, y1 + 44, 'Finger speed, mm/s', { a: 'middle', c: SOFT })]
      }), 'The default curve and Glide’s default factor of 2. The phone gets the value the curve gives at twice the finger’s speed.'),
    }
  },

  // ---------- UDP and TCP --------------------------------------------------------------------
  channels: () => ({
    text: 'UDP only: moves and scrolls. Both channels: button down, button up, finger down and scroll end. TCP only: taps sent as a click, keys, shortcuts, text and media keys.',
    html: figure('What travels where', `<table class="where"><thead><tr><th scope="col">Message</th><th scope="col">UDP</th><th scope="col">TCP</th><th scope="col">Why</th></tr></thead><tbody>${[['Move, scroll', 1, 0, 'Only the newest one matters'], ['Button down, button up', 1, 1, 'Must arrive, and in step with the moves'], ['Finger down, end of scroll', 1, 1, 'The same'], ['Click, key, shortcut, text, media key', 0, 1, 'Must arrive, in order']].map(([m, u, t, why]) => `<tr><th scope="row">${m}</th><td class="u">${u ? 'yes' : ''}</td><td class="t">${t ? 'yes' : ''}</td><td>${why}</td></tr>`).join('')}</tbody></table>`,
      'When a message goes down both, the Mac uses the first copy and ignores the second.'),
  }),

  lost: () => {
    const lost = 4, back = 7.5, step = 11, trip = 6, total = 230, xs = range(20), hit = 7, resend = trip + (hit + 6) * step + 6
    const udp: [number, number][] = [[0, 0]], tcp: [number, number][] = [[0, 0]]
    const put = (k: [number, number][], t: number, p: number) => { k.push([t, k.at(-1)![1]], [t + .1, p]) }
    let u = 0
    for (const i of xs) { const t = i * step + trip; if (i !== hit) { u++; put(udp, t, u / 20) } if (i < hit || t >= resend) put(tcp, t, (i + 1) / 20); else if (t + step >= resend) put(tcp, resend, (i + 1) / 20) }
    return {
      text: 'Illustration: nine moves are sent and number 4 is lost. Over UDP, moves 5 to 9 are used as they arrive. Over TCP, 5, 6 and 7 arrive but wait until 4 has been sent again, then 4, 5, 6 and 7 are applied at once: the pointer freezes, then jumps.',
      html: figure('Packet 4 gets lost', svg('Two timelines. Over UDP, packet 4 is lost and packets 5 to 9 are used as they arrive. Over TCP, packets 5, 6 and 7 arrive but wait until 4 is sent again, then all four are applied at once.', (slim, w) => {
        const x0 = slim ? 62 : 92, slant = slim ? 12 : 34, d = (w - x0 - slant - 8) / 8, X = (i: number) => x0 + (i - 1) * d, T = X(back) + slant, top = slim ? 64 : 66, low = top + (slim ? 84 : 96)
        const draw = (tcpOn: boolean, y: number) => {
          const c = tcpOn ? P : C, num = (x: number, yy: number, n: number, col = W) => say(x, yy, n, { a: 'middle', c: col, halo: 1 })
          let out = say(0, 16, `<tspan class="b">${tcpOn ? 'TCP' : 'UDP'}</tspan><tspan dx="10" fill="${SOFT}">${tcpOn ? '5, 6 and 7 wait for 4' : '5 to 9 carry on'}</tspan>`)
          out += say(0, top + 5, 'iPhone', { b: 1 }) + say(0, low + 5, 'Mac', { b: 1 }) + rule(x0 - 8, top, w, top, .25) + rule(x0 - 8, low, w, low, .25)
          for (const i of range(9).map(k => k + 1)) {
            const dead = i === lost, held = tcpOn && i > lost && i < 8, my = top + (low - top) * .5, mx = X(i) + slant * .5
            out += line(X(i), top, dead ? mx : X(i) + slant, dead ? my : low, c, 1.5, `opacity="${dead ? .5 : .8}"`) + (dead ? cross(mx, my) : '') + dot(X(i), top, 3.5, W) + num(X(i), top - 13, i)
            if (!dead) out += (held ? ring : dot)(X(i) + slant, low, held ? 3.8 : 4, c) + num(X(i) + slant, low + 23, i, held ? SOFT : W)
          }
          if (tcpOn) {
            out += line(X(back), top, T, low, A, 1.5, 'stroke-dasharray="5 4"') + dot(X(back), top, 3.5, A) + num(X(back), top - 13, 4, A) + dot(T, low, 4, A)
            const by = low + 40, a = X(3) + slant, b = T - (slim ? 8 : 14)
            out += `<path d="M${r(a)} ${by - 6}v6H${r(b)}v-6" stroke="${SOFT}" stroke-width="1"/>` + say((a + b) / 2, by + 20, 'pointer still', { a: 'middle' })
            out += [4, 5, 6, 7].map((k, i) => num(T, low + 23 + i * 17, k, i ? W : A)).join('') + say(T + 12, low + 62, slim ? 'at once' : 'all applied at once', { b: 1 })
          }
          return `<g transform="translate(0 ${y})">${out}</g>`
        }
        const first = low + 62
        return [first + low + 84, draw(false, 0) + draw(true, first)]
      }) + `<p class="title">The same thing, seen on the Mac’s screen</p>` + replay('Two replays of one stroke. Over UDP the pointer moves evenly, with one step a little longer. Over TCP it stops part of the way, then jumps ahead.', [
        { name: 'UDP', note: 'one step short, never stops', c: C, keys: udp }, { name: 'TCP', note: 'stops, then jumps', c: P, keys: tcp }], total),
      'Illustration, not a measurement. Above, time runs left to right. Below, each ring is a place the pointer was drawn, one per frame on a 60 Hz screen, replayed about 20 times slower.', ` data-ms="${total}" data-slow="20"`) + SCRIPT,
    }
  },

  drag: () => ({
    text: 'Illustration: if button down goes over TCP alone, it can arrive after the first moves sent over UDP, so the start of the drag becomes plain pointer movement. Sent on both channels, the UDP copy arrives in step with the moves and the late TCP copy is ignored.',
    html: figure('A press that arrives late', svg('Two cases. With the press on TCP only, it arrives after three moves, so those moves are not part of the drag. With the press on both channels, the first copy starts the drag and the late copy is ignored.', (slim, w) => {
      const half = slim ? w : (w - 64) / 2, x0 = 58, d = (half - x0 - 8) / 6, tcp = 66, udp = 104, end = 146
      const panel = (both: boolean, x: number, y: number) => {
        const X = (i: number) => x0 + 4 + i * d, late = X(3.5)
        const press = (px: number, py: number, c = W) => line(px, py - 9, px, py + 9, c, 2.5)
        return `<g transform="translate(${x} ${y})">${say(0, 16, both ? 'Press on both channels' : 'Press on TCP only', { b: 1 })}${say(0, tcp + 5, 'TCP', { c: SOFT })}${say(0, udp + 5, 'UDP', { c: SOFT })}${say(0, end + 5, 'Mac', { b: 1 })}`
          + rule(x0, tcp, half, tcp, .25) + rule(x0, udp, half, udp, .25) + [1, 2, 3, 4, 5, 6].map(i => dot(X(i), udp, 4, C)).join('')
          + press(late, tcp, both ? DIM : A) + say(late, tcp - 18, both ? 'second copy, ignored' : 'press arrives', { a: 'middle', c: both ? SOFT : A })
          + (both ? press(X(0), udp, A) + line(X(0), udp + 12, X(0), end - 6, A, 1, 'stroke-dasharray="3 4"') + line(X(0), end, half, end, A, 3) + say((X(0) + half) / 2, end + 24, 'drags from the first move', { a: 'middle' })
            : line(late, tcp + 12, late, end - 6, A, 1, 'stroke-dasharray="3 4"') + line(X(1), end, late, end, DIM, 3) + line(late, end, half, end, A, 3) + say((X(1) + late) / 2, end + 24, 'only moves', { a: 'middle', c: SOFT }) + say((late + half) / 2, end + 24, 'drags', { a: 'middle' }))
          + '</g>'
      }
      return slim ? [398, panel(false, 0, 0) + panel(true, 0, 222)] : [176, panel(false, 0, 0) + panel(true, half + 64, 0)]
    }), 'Illustration, time left to right. Blue dots are moves, the amber mark is button down.'),
  }),

  packet: () => {
    // dx 12.5, dy -3.25, sampled at tick 8000: exactly what GlideMessage.move encodes to.
    const row = (cells: [string, string][]) => `<div class="hex">${cells.map(([b, c]) => `<span class="${c}">${b}</span>`).join('')}</div>`
    return {
      text: `A move, for example \`01 00 C8 FF CC 1F 40\`:\n\n| Bytes | Field | Format | In the example |\n| --- | --- | --- | --- |\n| 1 | Type | \`01\` for a move | move |\n| 2 | Distance across | Signed 16-bit, in 1/16 point | \`00C8\` = 200, 12.5 points right |\n| 2 | Distance down | Signed 16-bit, in 1/16 point | \`FFCC\` = -52, 3.25 points up |\n| 2 | Time the finger was sampled | 16-bit clock, in 1/4 ms | \`1F40\` = 8000, 2,000 ms on the clock |\n\nA left click is one byte, \`14\`. The text “hi” is \`80 02 68 69\`: type, length, then the letters.`,
      html: figure('A move is seven bytes', row([['01', 'a'], ['00', 'b'], ['C8', 'b'], ['FF', 'c'], ['CC', 'c'], ['1F', 'd'], ['40', 'd']])
        + `<ul class="parts"><li class="a"><b>Type</b><span>a move</span></li><li class="b"><b>Distance across</b><span>200 ÷ 16 = 12.5 points right</span></li><li class="c"><b>Distance down</b><span>−52 ÷ 16 = −3.25, so 3.25 points up</span></li><li class="d"><b>When the finger was read</b><span>8,000 ÷ 4 = 2,000 ms on the clock</span></li></ul>`
        + `<div class="others"><div>${row([['14', 'a']])}<p><b>A left click</b><br>type only</p></div><div>${row([['80', 'a'], ['02', 'a'], ['68', 'b'], ['69', 'b']])}<p><b>Typing “hi”</b><br>type, length, then the letters</p></div></div>`,
        'Real messages from Glide’s protocol, in hexadecimal, most significant byte first. Distances are signed 16-bit numbers in 1/16 point. Time is a 16-bit count of quarter-milliseconds.'),
    }
  },

  // ---------- AWDL ---------------------------------------------------------------------------
  hop: () => ({
    text: 'Illustration: with peer-to-peer off, the radio stays on your network’s channel and evenly sent packets arrive evenly. With it on, the radio keeps leaving for the peer-to-peer channel. Packets sent meanwhile wait, then arrive together when it comes back.',
    html: figure('One radio, two channels', svg('Two timelines. With peer-to-peer off, evenly sent packets arrive evenly. With it on, the radio alternates between two channels and packets sent while it is away arrive in a clump when it returns.', (slim, w) => {
      const cyc = 7, n = slim ? 17 : 24, x0 = slim ? 62 : 92, d = (w - x0 - 14) / (n - 1), top = 48, up = 82, down = 112, bot = 146, lag = slim ? 4 : 8, rad = slim ? 2.8 : 3.6
      const X = (i: number) => x0 + i * d, away = (i: number) => i % cyc >= 3, back = (i: number) => (Math.floor(i / cyc) + 1) * cyc
      const panel = (on: boolean, y: number) => {
        let out = say(0, 14, on ? 'Peer-to-peer on' : 'Peer-to-peer off', { b: 1 }) + say(0, top + 5, 'iPhone', { c: SOFT }) + say(0, (up + down) / 2 + 5, 'Radio', { c: SOFT }) + say(0, bot + 5, 'Mac', { c: SOFT }) + rule(x0 - 8, bot, w, bot, .25) + rule(x0 - 8, top, w, top, .25)
        out += range(n).map(i => { const held = on && away(i), ax = held ? X(back(i)) + lag - (back(i) - i) * (slim ? 5 : 7) : X(i) + lag, c = held ? P : C; return line(X(i), top, ax, bot, c, 1, 'opacity=".6"') + dot(X(i), top, rad, W) + dot(ax, bot, rad, c) }).join('')
        const label = (x: number, yy: number, s: string, c: string) => say(x, yy, s, { a: 'middle', halo: 1, c })
        if (!on) return `<g transform="translate(0 ${y})">${out}${line(x0 - 8, up, w, up, C, 3)}${label((x0 + w) / 2, up + 23, 'always on your channel', C)}</g>`
        let path = `M${r(x0 - 8)} ${up}`
        for (let i = 0; i < n; i += cyc) { const a = X(i + 2.55), b = X(i + 6.55); path += i + cyc > n ? `H${w}` : `H${r(a)}V${down}H${r(b)}V${up}` }
        out += stroke(path, W, 1.5) + range(Math.ceil(n / cyc)).map(k => { const i = k * cyc; return line(k ? X(i - .45) : x0 - 8, up, Math.min(w, X(i + 2.55)), up, C, 3) + (i + cyc > n ? '' : line(X(i + 2.55), down, X(i + 6.55), down, P, 3)) }).join('')
        out += label(X(4.55), down - 11, slim ? 'away' : 'other channel', P) + (slim ? '' : label(X(1), up + 23, 'yours', C))
        return `<g transform="translate(0 ${y})">${out}</g>`
      }
      return [bot * 2 + 58, panel(false, 0) + panel(true, bot + 48)]
    }), 'Illustration. Blue packets get straight through. Pink ones are sent while the radio is away and arrive together when it returns. The real schedule is Apple’s and isn’t this regular; the clumps and gaps are what we saw.'),
  }),

  lateness: () => ({
    text: '| Setup | 95th percentile lateness |\n| --- | --- |\n| Both devices on the same Wi-Fi, peer-to-peer off | about 3 ms |\n| Same network, a peer-to-peer listener open and idle | 50–100 ms |',
    html: figure('95th percentile lateness, peer-to-peer off and on', svg('95th percentile packet lateness. Peer-to-peer off: about 3 milliseconds. A peer-to-peer listener open and idle: 50 to 100 milliseconds.', (slim, w) => {
      const x0 = slim ? 1 : 190, x1 = w - 22, X = (v: number) => x0 + v / 100 * (x1 - x0), a = slim ? 44 : 34, b = slim ? 116 : 90, base = b + 32
      return [base + 28, [0, 25, 50, 75, 100].map(v => rule(X(v), 8, X(v), base, v ? .1 : .4) + say(X(v), base + 22, v === 100 ? '100 ms' : v, { a: v || !slim ? 'middle' : undefined, c: SOFT })).join('')
        + (slim ? say(0, a - 20, 'Off', { b: 1, halo: 1 }) + say(0, b - 20, 'Listener open, idle', { b: 1, halo: 1 }) : say(0, a + 5, 'Off', { b: 1 }) + say(0, b - 3, 'Listener open,', { b: 1 }) + say(0, b + 16, 'nobody using it', { b: 1 }))
        + dot(X(3), a, 5.5, C) + say(X(3) + 16, a + 6, 'about 3 ms', { b: 1, s: slim ? 16 : 19, halo: 1 })
        + line(X(50), b, X(100), b, P, 2.5) + line(X(50), b - 8, X(50), b + 8, P, 2) + line(X(100), b - 8, X(100), b + 8, P, 2) + say(X(75), b - 14, '50 to 100 ms', { a: 'middle', b: 1, s: slim ? 16 : 19, halo: 1 })]
    }), 'Measured on our own devices and network, not in a lab. The pink line is a range. 95 packets in 100 did better than this.'),
  }),

  fallback: () => ({
    text: 'With no shared network: the phone looks for the ordinary service from the start, and for the direct one after two seconds. The Mac always runs the ordinary listener, and opens the direct one only while it isn’t on Wi-Fi, or while the Mac app’s menu is open and for a minute after, with no phone connected.',
    html: figure('Peer-to-peer only when nothing else works', svg('Timeline. The iPhone looks for the ordinary service from zero seconds and the direct one from two seconds. The Mac keeps an ordinary listener open always and a direct one only when needed.', (slim, w) => {
      const x0 = slim ? 0 : 92, X = (s: number) => x0 + s / 5 * (w - x0), base = slim ? 292 : 236
      const ys = slim ? [54, 108, 198, 252] : [40, 88, 152, 200]
      const rows: [string, number, string][] = [['looks on the shared network', 0, C], ['looks for a direct link, if still not connected', 2, P], ['listens on the shared network, always', 0, C], [slim ? 'direct link, only when needed' : 'listens for a direct link, only when needed', 2, P]]
      return [base + 28, [0, 1, 2, 3, 4, 5].map(s => rule(X(s), 8, X(s), base, s === 2 ? .4 : .1) + say(X(s), base + 22, s === 5 ? '5 s' : s, { a: s ? s === 5 ? 'end' : 'middle' : slim ? undefined : 'middle', c: SOFT })).join('')
        + (slim ? say(0, 14, 'iPhone', { b: 1, halo: 1 }) + say(0, 160, 'Mac', { b: 1, halo: 1 }) : say(0, ys[0] + 5, 'iPhone', { b: 1 }) + say(0, ys[2] + 5, 'Mac', { b: 1 }))
        + rows.map(([what, from, c], i) => line(X(from), ys[i], w - 1, ys[i], c, 2) + dot(X(from) + (slim && !from ? 4 : 0), ys[i], 4.5, c) + head(w, ys[i], c) + say(X(from) + (from && !slim ? 12 : slim ? 0 : 12), ys[i] - 12, slim && i === 1 ? 'also looks for a direct link' : what, { halo: 1 })).join('')]
    }), 'The two-second wait is the phone’s. The Mac opens the direct listener when it isn’t on Wi-Fi itself, or for a minute after someone opens the Mac app’s menu with no phone connected.'),
  }),

  // ---------- Scrolling ----------------------------------------------------------------------
  phases: () => ({
    text: '| Moment | Scroll phase | Momentum phase |\n| --- | --- | --- |\n| Fingers start to scroll | 1 (began) | 0 |\n| Fingers keep moving | 2 (changed) | 0 |\n| Fingers lift | 4 (ended) | 0 |\n| Coasting starts | 0 | 1 (began) |\n| Coasting continues | 0 | 2 (continue) |\n| Coasting ends | 0 | 3 (ended) |',
    html: figure('The events in one flick', svg('Scroll distance of each event with its two phase values below. Fingers on the glass: scroll phase 1, then 2s, then 4 at lift, momentum phase 0. Coasting: scroll phase 0, momentum phase 1, then 2s, then 3.', (slim, w) => {
      const s = [1, 2, 2, 2, 2, 4, 0, 0, 0, 0, 0, 0], m = [0, 0, 0, 0, 0, 0, 1, 2, 2, 2, 2, 3], v = [.12, .5, .78, .95, 1, 0, .8, .54, .36, .24, .16, 0]
      const x0 = slim ? 0 : 140, d = (w - x0) / 12, X = (i: number) => x0 + (i + .5) * d, base = slim ? 170 : 206, Y = (q: number) => base - q * (base - 56), lift = x0 + 6 * d
      const r1 = base + (slim ? 52 : 36), r2 = r1 + (slim ? 54 : 34)
      const row = (a: number[], y: number, c: string) => a.map((q, i) => say(X(i), y, q, { a: 'middle', c: q ? c : DIM, b: q ? 1 : undefined, s: slim ? 16 : 19 })).join('')
      return [r2 + (slim ? 10 : 44), rule(x0, base, w, base, .4) + line(lift, 8, lift, slim ? base : r2 + 10, W, 1, 'opacity=".4"')
        + say(lift - 12, 20, 'fingers down', { a: 'end', c: C }) + say(lift + 12, 20, slim ? 'you keep it going' : 'fingers off: you keep it going', { c: P })
        + v.map((q, i) => (q ? line(X(i), base, X(i), Y(q), i < 6 ? C : P, 2) : '') + (q ? dot : ring)(X(i), Y(q), 4, i < 6 ? C : P)).join('')
        + (slim ? say(0, r1 - 25, 'Scroll phase', { c: SOFT }) + say(0, r2 - 25, 'Momentum phase', { c: SOFT }) : say(0, r1, 'Scroll phase', { c: SOFT }) + say(0, r2, 'Momentum phase', { c: SOFT }) + say(0, base - 4, 'Distance', { c: SOFT }))
        + row(s, r1, C) + row(m, r2, P)
        + (slim ? '' : ['began', 'changed', '', '', '', 'ended', 'began', 'continue', '', '', '', 'ended'].map((t, i) => t ? say(X(i), r2 + 32, t, { a: 'middle', c: SOFT }) : '').join(''))]
    }), 'Illustration. Each column is one event you post, with the distance and the two phase values it carries. 1 is began, 2 is changed or continue, and the gesture ends with 4, the momentum with 3.'),
  }),

  coast: () => {
    const starts = [2000, 1000, 400], secs = (v: number) => Math.log(v / 10) / 4.6, px = (v: number) => Math.round((v - 10) / 4.6 / 5) * 5
    return {
      text: `With these numbers, ${starts.map(v => `lifting at ${v.toLocaleString('en-GB')} px/s coasts for ${secs(v).toFixed(2)} s and about ${px(v)} px`).join('; ')}. Below 160 px/s the page stops where you left it.`,
      html: figure('How long a flick coasts', svg(starts.map(v => `Lifting at ${v} pixels a second coasts for ${secs(v).toFixed(2)} seconds.`).join(' '), (slim, w) => {
        const x0 = slim ? 40 : 52, x1 = w - 10, y0 = 44, y1 = slim ? 280 : 340, X = (t: number) => x0 + t / 1.25 * (x1 - x0), Y = (v: number) => y1 - v / 2100 * (y1 - y0), tone = [P, A, C]
        return [y1 + 50, say(0, 14, 'Scroll speed, pixels per second', { c: SOFT }) + [0, 500, 1000, 1500, 2000].map(v => rule(x0, Y(v), x1, Y(v), v ? .1 : .4) + say(x0 - 8, Y(v) + 5, v.toLocaleString('en-GB'), { a: 'end', c: SOFT })).join('')
          + line(x0, Y(160), x1, Y(160), W, 1, 'stroke-dasharray="3 4" opacity=".6"') + say(x1, Y(160) - 9, 'under 160: no coasting', { a: 'end', halo: 1 })
          + starts.map((v, i) => stroke(curve(60, k => { const t = secs(v) * k / 60; return [X(t), Y(v * Math.exp(-4.6 * t))] }), tone[i], 2) + dot(X(0), Y(v), 4, tone[i]) + ring(X(secs(v)), Y(10), 3.5, tone[i])).join('')
          + starts.map((v, i) => { const lx = slim ? X(.44) : X(.5), ly = Y(1720 - i * (slim ? 420 : 330)); return line(lx, ly - 5, lx + 16, ly - 5, tone[i], 2) + say(lx + 24, ly, `<tspan class="b">${secs(v).toFixed(2)} s, ${px(v)} px</tspan>${slim ? '' : `<tspan dx="10" fill="${SOFT}">lifted at ${v.toLocaleString('en-GB')} px/s</tspan>`}`, { halo: 1 }) + (slim ? say(lx + 24, ly + 16, `from ${v.toLocaleString('en-GB')} px/s`, { c: SOFT, halo: 1 }) : '') }).join('')
          + (slim ? [0, .5, 1] : [0, .25, .5, .75, 1, 1.25]).map(t => say(X(t), y1 + 24, t, { a: t ? 'middle' : undefined, c: SOFT })).join('') + say((x0 + x1) / 2, y1 + 46, 'Seconds after the fingers lift', { a: 'middle', c: SOFT })]
      }), 'Calculated from the numbers above: how long each flick lasts and how far it goes.'),
    }
  },

  crumbs: () => {
    const kept = [0, 0, 1, 0, 1, 0, 0, 1, 0, 1]
    return {
      text: 'Example: ten events of 0.4 pixels each. Rounded one by one they all become 0 and the page never moves. Carrying the remainder forward posts 0 0 1 0 1 0 0 1 0 1, which is the full 4 pixels.',
      html: figure('Ten scrolls of 0.4 pixels', `<table class="crumbs"><tbody><tr><th scope="row">Rounded one by one</th>${kept.map(() => '<td>0</td>').join('')}<td class="sum">0 px</td></tr><tr><th scope="row">Remainder carried</th>${kept.map(q => `<td${q ? ' class="on"' : ''}>${q}</td>`).join('')}<td class="sum">4 px</td></tr></tbody></table>`,
        'The whole pixels posted in each event.'),
    }
  },

  // ---------- Pairing ------------------------------------------------------------------------
  handshake: () => ({
    // The keys are HKDF-SHA256 of 407193 and 407194 with the salt and info from the article's code.
    text: `1. The Mac shows a random six-digit code and a person types it into the iPhone. The code itself never crosses the network.\n2. Both run HKDF-SHA256 on it and get the same 256-bit key. With the code 407193 and the salt and info below, that key starts \`043c5991\`; with 407194 it starts \`efe33a43\`.\n3. They exchange fresh, one-time public keys (ECDHE).\n4. Each side mixes the pre-shared key with the ECDHE secret into the session keys.\n5. Each proves it got the same result (the Finished messages). A wrong code fails here.\n6. Everything after that is encrypted.`,
    html: figure('From six digits to an encrypted connection', svg('Sequence diagram. The Mac shows 407193 and you type it on the iPhone. Both derive the same key with HKDF-SHA256. They exchange one-time public keys, mix both secrets into session keys, and check each other’s result. A wrong code stops at that check. Everything after it is encrypted.', (slim, w) => {
      const a = slim ? 1 : 132, b = w - a, mid = w / 2, L = a + (slim ? 12 : 20), R = b - (slim ? 12 : 20)
      let y = 52, out = say(a, 18, 'Mac', { b: 1, a: slim ? undefined : 'middle', s: 17 }) + say(b, 18, 'iPhone', { b: 1, a: slim ? 'end' : 'middle', s: 17 })
      const both = (l: string, rr: string, l2: string, r2: string, o: Say = {}) => { out += dot(a, y - 5, 3.5, W) + dot(b, y - 5, 3.5, W) + say(L, y, l, { c: SOFT }) + say(R, y, rr, { a: 'end', c: SOFT }) + say(L, y + 22, l2, o) + say(R, y + 22, r2, { ...o, a: 'end' }); y += 74 }
      const send = (s: string, note: string, c: string, solid = 0) => { out += say(mid, y - 2, s, { a: 'middle', b: 1, halo: 1 }) + line(a + 2, y + 12, b - 2, y + 12, c, solid ? 3 : 1.5) + head(b - 2, y + 12, c) + head(a + 2, y + 12, c, 180) + (note ? say(mid, y + 33, note, { a: 'middle', c: SOFT, halo: 1 }) : ''); y += note ? 80 : 66 }
      both('shows a random code', 'you type it in', '407193', '407193', { mono: 1, s: 19 })
      both('HKDF-SHA256', 'HKDF-SHA256', '043c5991…', '043c5991…', { mono: 1, c: A, s: slim ? 14 : 16 })
      send('one-time public keys', 'ECDHE, new for every connection', W)
      both('both secrets', 'both secrets', 'session keys', 'session keys')
      send('Finished: same result?', 'a wrong code stops here', A)
      send('clicks and keys, encrypted', '', C, 1)
      return [y - 24, rule(a, 30, a, y - 30, .3) + rule(b, 30, b, y - 30, .3) + out]
    }), 'The code never crosses the network. The key shown is the start of what the Swift below gives for 407193. One digit off, 407194, gives <code>efe33a43…</code>, so the two sides disagree.'),
  }),

  attacks: () => ({
    text: '| Someone who… | Plain PSK suite | ECDHE_PSK |\n| --- | --- | --- |\n| Connects without the code | Refused | Refused |\n| Records traffic, then gets the code later | Can read all of it | Can’t read it |\n| Records traffic and tries all million codes on it | Can read all of it | Can’t read it |\n| Is skilled, on your network and actively attacking | Not safe | Not safe |',
    html: figure('Who gets in', `<table class="attacks"><thead><tr><th scope="col">Someone who…</th><th scope="col">Plain PSK</th><th scope="col">ECDHE_PSK</th></tr></thead><tbody>`
      + [['connects without the code', 'refused', 'refused'], ['records traffic, then learns the code', 'reads it all', 'reads nothing'], ['records traffic, then tries all million codes on it', 'reads it all', 'reads nothing'], ['is skilled and actively attacks the connection', 'not safe', 'not safe']].map(([n, ...v]) => `<tr><th scope="row">${n}</th>${v.map(x => `<td${/all|not safe/.test(x) ? ' class="bad"' : ''}>${x}</td>`).join('')}</tr>`).join('') + '</tbody></table>',
      'The last row is the limit of any short code used this way.'),
  }),

  // ---------- Now Playing --------------------------------------------------------------------
  ask: () => ({
    text: 'Your app asks MediaRemote directly: no answer since macOS 15.4. Your app starts osascript, which is Apple’s own program; osascript asks MediaRemote, gets the answer, and prints it as a line of JSON your app reads from a pipe.',
    html: figure('Asking through one of Apple’s own programs', svg('Your app asking MediaRemote directly gets nothing. Your app starting osascript, which asks MediaRemote, gets an answer back as JSON.', (slim, w) => {
      const node = (x: number, y: number, t: string, sub: string, nw: number) => `<rect x="${x + .5}" y="${y + .5}" width="${nw}" height="58" rx="8" stroke="#fff" stroke-opacity=".35"/>` + say(x + nw / 2, y + 25, t, { a: 'middle', b: 1, s: 16 }) + say(x + nw / 2, y + 45, sub, { a: 'middle', c: SOFT })
      if (slim) {
        const x = 0, nw = 172
        return [350, node(x, 0, 'Your app', 'not made by Apple', nw) + node(x, 145, 'osascript', 'made by Apple', nw) + node(x, 290, 'MediaRemote', 'private framework', nw)
          + [[60, 'starts', 'JSON'], [205, 'asks', 'title, artist']].map(([y, a, b]) => line(56, +y, 56, +y + 82, C) + head(56, +y + 84, C, 90) + say(46, +y + 47, a, { a: 'end' }) + line(82, +y + 2, 82, +y + 84, C) + head(82, +y + 1, C, -90) + say(92, +y + 47, b)).join('')
          + `<path d="M172 29H206V148M206 172V319H176" stroke="${P}" stroke-width="1.5" stroke-dasharray="5 5"/>` + head(174, 319, P, 180) + cross(206, 160, P) + say(222, 156, 'no answer', { b: 1 }) + say(222, 174, 'since 15.4', { c: SOFT })]
      }
      const y = 74, nw = 172, xs = [0, 326, 652]
      return [y + 78, node(xs[0], y, 'Your app', 'not made by Apple', nw) + node(xs[1], y, 'osascript', 'made by Apple', nw) + node(xs[2], y, 'MediaRemote', 'private framework', nw)
        + `<path d="M86 ${y}V18H268M560 18H738V${y - 2}" stroke="${P}" stroke-width="1.5" stroke-dasharray="5 5"/>` + head(738, y, P, 90) + cross(284, 18, P) + say(302, 23, `<tspan class="b">no answer</tspan><tspan dx="6" fill="${SOFT}">since macOS 15.4</tspan>`)
        + [[172, 'starts', 'JSON, one line at a time'], [498, 'asks', 'title, artist, app']].map(([x, a, b]) => line(+x + 6, y + 20, +x + 146, y + 20, C) + head(+x + 148, y + 20, C) + say(+x + 77, y + 10, a, { a: 'middle' }) + line(+x + 10, y + 40, +x + 150, y + 40, C) + head(+x + 7, y + 40, C, 180) + say(+x + 77, y + 60, b === 'JSON, one line at a time' ? 'lines of JSON' : b, { a: 'middle' })).join('')]
    }), 'MediaRemote still works. It only checks who is asking.'),
  }),

  poll: () => ({
    text: 'Illustration of one session: the phone opens its Remote tab and the script starts. It checks about three times a second but prints a line only when the answer changes, for example on a new song or a pause. When the tab closes, the script is stopped.',
    html: figure('Checks often, prints rarely', svg('Timeline of a session. The script checks at a steady rate and prints a line only at the start, when a song changes and when it is paused. It stops when the phone’s Remote tab closes.', (slim, w) => {
      const n = slim ? 22 : 40, d = (w - 2) / (n - 1), X = (i: number) => 1 + i * d, says = slim ? [0, 8, 15] : [0, 15, 29], y = 62, what = ['“Song A”, playing', '“Song B”, playing', 'paused']
      return [slim ? 172 : 116, say(0, 16, 'Remote tab opens') + say(w, 16, 'and closes', { a: 'end' }) + rule(X(0), 28, X(0), y, .5) + rule(X(n - 1), 28, X(n - 1), y, .5) + rule(0, y, w, y, .3)
        + range(n).map(i => says.includes(i) ? '' : line(X(i), y - 5, X(i), y + 5, SOFT, 1.5)).join('')
        + [0, 1].map(pass => says.map((i, k) => { const yy = slim ? y + 38 + k * 32 : y + 42; return pass ? say(X(i) + 8, yy, what[k], { b: 1, halo: 1 }) : line(X(i), y - 9, X(i), yy + 2, A, 2) }).join('')).join('')]
    }), 'Illustration. Grey ticks are checks, about three a second. Amber ones print a line of JSON for the app to read.'),
  }),

  // ---------- Jitter buffer ------------------------------------------------------------------
  stutter: () => {
    const { raw, held, total } = clumps()
    return {
      text: 'Illustration: the same stroke twice. Applied on arrival, the pointer stops and jumps. Through a jitter buffer it moves evenly and finishes a few milliseconds later, in the same place.',
      html: figure('The same stroke, twice', replay('Two replays of one stroke. As packets arrive, the pointer moves in uneven jumps. Through a jitter buffer it moves in even steps.', [{ name: 'On arrival', note: 'waits, then jumps', c: P, keys: raw }, { name: 'Jitter buffer', note: 'even, a little later', c: C, keys: held }], total),
        'Illustration, about 20 times slower than life. Each ring is a place the pointer was drawn, one per frame on a 60 Hz screen. Even gaps look smooth. Uneven gaps are the stutter.', ` data-ms="${total}" data-slow="20"`) + SCRIPT,
    }
  },

  playout: () => ({
    text: 'Illustration of twelve samples taken 8 ms apart. They arrive in clumps of three or four. The buffer plays each one over its own 8 ms, all shifted by the same wait, so the pace matches the finger again.',
    html: figure('Clumps in, even motion out', svg('Three rows. Finger samples evenly spaced. The same samples arriving in clumps. The same samples played back evenly, all shifted later by one fixed wait.', (slim, w) => {
      const { sent, came, wait } = clumps(12), span = 12 * 8 + wait, x0 = slim ? 66 : 150, X = (t: number) => x0 + t / span * (w - x0 - 4), [a, b, c] = slim ? [40, 126, 206] : [46, 146, 236]
      const pile = (i: number) => b - came.slice(i + 1).filter(k => k - came[i] < 5).length * (slim ? 8 : 10)
      const label = (y: number, s: string, t: string) => say(0, y - 1, s, { b: 1 }) + say(0, y + 17, t, { c: SOFT })
      return [c + 28, label(a, 'iPhone', 'reads') + label(b, 'Mac', 'receives') + label(c, 'Mac', 'moves') + [a, b, c].map(y => rule(x0 - 8, y, w, y, .25)).join('')
        + sent.map((s, i) => line(X(s), a, X(came[i]), pile(i), P, 1, 'opacity=".7"') + line(X(came[i]), pile(i), X(s + wait - 4), c, C, 1, 'opacity=".6"')).join('')
        + sent.map((s, i) => dot(X(s), a, slim ? 3 : 4, W) + dot(X(came[i]), pile(i), slim ? 3 : 4, P) + line(X(s + wait - 8) + 1.5, c, X(s + wait) - 1.5, c, C, slim ? 5 : 6)).join('')
        + line(X(0), 14, X(wait), 14, A) + head(X(wait), 14, A) + line(X(0), 8, X(0), 20, A) + line(X(wait), 20, X(wait), c, A, 1, 'stroke-dasharray="2 5" opacity=".8"') + say(X(wait) + 9, 19, slim ? 'the wait, always the same' : 'the wait, the same for every sample', { c: A })]
    }), 'Illustration, time left to right. Stacked dots arrived together. Each blue dash is one sample, played back over the time the finger took to make it.'),
  }),

  wait: () => ({
    text: 'Wait = 95th percentile lateness + time between samples + 1 ms, never under 4 ms or over 45 ms. With about 3 ms of lateness and samples 8 ms apart, 3 + 8 + 1 = 12 ms. With 50 ms of lateness, 50 + 8 + 1 = 59, so the 45 ms limit applies.',
    html: figure('Wait = lateness + time between samples + 1 ms', svg('Good Wi-Fi: 3 plus 8 plus 1 is 12 milliseconds. With peer-to-peer on: 50 plus 8 plus 1 is 59, cut to the 45 millisecond limit.', (slim, w) => {
      const x0 = slim ? 1 : 150, x1 = w - 14, X = (v: number) => x0 + v / 60 * (x1 - x0), ys = slim ? [52, 122] : [40, 104], base = ys[1] + 34
      return [base + 28, [0, 15, 30, 45, 60].map(v => rule(X(v), 22, X(v), base, v ? .1 : .4) + say(X(v), base + 22, v === 60 ? '60 ms' : v, { a: v ? v === 60 && slim ? 'end' : 'middle' : slim ? undefined : 'middle', c: SOFT })).join('')
        + line(X(45), 22, X(45), base, W, 1.5) + say(X(45), 14, 'limit, 45 ms', { a: 'middle' })
        + ([['Good Wi-Fi', 3], ['Peer-to-peer on', 50]] as [string, number][]).map(([n, late], i) => {
          const y = ys[i], over = late + 9 > 45
          return (slim ? say(0, y - 18, n, { b: 1, halo: 1 }) : say(0, y + 5, n, { b: 1 })) + line(X(0), y, X(late) - 1, y, P, 5) + line(X(late) + 1, y, X(late + 8) - 1, y, C, 5) + line(X(late + 8) + 1, y, X(late + 9), y, A, 5)
            + (over ? say(X(22), y + 24, `50 + 8 + 1 = 59, cut to <tspan class="b">45 ms</tspan>`, { a: 'middle', halo: 1 }) : say(X(12) + 12, y + 5, `3 + 8 + 1 = <tspan class="b">12 ms</tspan>`, { halo: 1 }))
        }).join('')]
    }), 'Pink is the 95th percentile lateness, about 3 ms and 50 ms in <a href="/engineering/awdl-wifi-latency">our peer-to-peer Wi-Fi article</a>. Blue is the usual 8 ms between samples. Amber is the last millisecond. The wait is never under 4 ms.'),
  }),
}

/** Samples 8 ms apart that reach the Mac in clumps, and the two ways to use them. */
function clumps(n = 24) {
  const sent = range(n).map(i => i * 8), ends = [0, 1, 4, 8, 11, 12, 16, 19, 20, 23]
  const came = sent.map((_, i) => { const e = ends.find(k => k >= i)!; return sent[Math.min(e, n - 1)] + 2 + (i - e) * .4 })
  const late = Math.max(...came.map((c, i) => c - sent[i])), wait = Math.ceil(late + 8 + 1), total = Math.ceil(n * 8 + wait)
  const raw: [number, number][] = [[0, 0]]
  came.forEach((t, i) => raw.push([t, raw.at(-1)![1]], [t + .1, (i + 1) / n]))
  return { sent, came, wait, total, raw, held: [[0, 0], [wait - 8, 0], [wait + (n - 1) * 8, 1]] as [number, number][] }
}
