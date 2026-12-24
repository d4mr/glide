// Engineering pages: the acceleration maths (also used at build time to draw the charts), the
// curve explorer, the pointer replays and the Copy buttons. Every figure reads fine without it.

// HIDAccelCurves from a MacBook Pro, raw 16.16 values, as in GlideHost/TrackpadAcceleration.swift:
// index, linear, parabolic, cubic, first tangent speed, second tangent speed.
export const curves = [
  [0, 65536, 0, 0, 484966, 1376256], [8192, 64881, 32768, 5243, 478413, 1310720],
  [32768, 64225, 43254, 6554, 471859, 1245184], [45056, 62915, 54395, 7864, 465306, 1179648],
  [57344, 61604, 65536, 9830, 458752, 1114112], [65536, 60293, 75366, 11796, 458752, 1048576],
  [98304, 58327, 85197, 13763, 458752, 983040], [131072, 56361, 95027, 15729, 458752, 917504],
  [163840, 54395, 108790, 18350, 458752, 851968], [196608, 65536, 123208, 23593, 458752, 786432],
].map(c => c.map(v => v / 65536))

const X_PER_MMS = 400 / 25.4 / 120 / (400 / 67)   // finger mm/s to the curve's own x
/** Pointer speed in points per second at a finger speed in mm/s. `piece` forces one of the three. */
export const speed = (curve, mms, piece) => {
  const [, a, b, c, t1, t2] = curves[curve], x = mms * X_PER_MMS
  const f = x => a * x + (b * x) ** 2 + (c * x) ** 3
  const m = a + 2 * t1 * b ** 2 + 3 * t1 ** 2 * c ** 3, k = f(t1) - m * t1
  const e = m * t2 + k, r = 2 * e * m
  piece ??= x <= t1 ? 1 : x <= t2 ? 2 : 3
  return [0, f(x), m * x + k, Math.sqrt(r * x + e * e - r * t2)][piece] * 96 / 67 * 120
}
/** Points the pointer travels per millimetre of finger. */
export const gain = (curve, mms) => speed(curve, mms) / mms
/** Finger speeds where the curve changes piece. */
export const bends = curve => curves[curve].slice(4).map(t => t / X_PER_MMS)

/** How far across the drawing a replayed pointer is after `p` (0 to 1) of the stroke. */
export const route = (p, w) => 8 + p * (w - 16)
/** Position at time `t` from [time, position] pairs. */
export const at = (keys, t) => {
  if (t <= keys[0][0]) return keys[0][1]
  for (let i = 1; i < keys.length; i++) {
    const [t0, p0] = keys[i - 1], [t1, p1] = keys[i]
    if (t < t1) return p0 + (p1 - p0) * (t - t0) / (t1 - t0)
  }
  return keys.at(-1)[1]
}
/** The explorer's plot: x is finger speed, y doubles at every grid line. */
export const plot = d => ({ x: v => d.x0 + v / 600 * (d.x1 - d.x0), y: g => d.y1 - Math.log2(g / 3) / Math.log2(200 / 3) * (d.y1 - d.y0) })
export const trace = (d, curve) => { const p = plot(d); return 'M' + Array.from({ length: 61 }, (_, i) => { const v = Math.max(i * 10, 2); return `${p.x(v).toFixed(1)} ${p.y(gain(curve, v)).toFixed(1)}` }).join('L') }

if (globalThis.document) {
  for (const box of document.querySelectorAll('.explore')) {
    const [step, finger] = box.querySelectorAll('input'), outs = box.querySelectorAll('output')
    const plots = [...box.closest('figure').querySelectorAll('svg')]
    const draw = () => {
      const c = +step.value, v = +finger.value, g = gain(c, v)
      outs[0].textContent = c === 3 ? `${+curves[c][0].toFixed(4)}, the default` : +curves[c][0].toFixed(4)
      outs[1].textContent = `${v} mm/s`
      outs[2].textContent = Math.round(g * 10)
      step.setAttribute('aria-valuetext', outs[0].textContent); finger.setAttribute('aria-valuetext', outs[1].textContent)
      for (const svg of plots) {
        const d = JSON.parse(svg.querySelector('.live').dataset.plot), p = plot(d), x = p.x(v), y = p.y(g)
        svg.querySelector('.live').innerHTML = `<path class="you" d="${trace(d, c)}"/><path class="hair" d="M${x} ${d.y0}V${d.y1}M${d.x0} ${y}H${x}"/><circle cx="${x}" cy="${y}" r="6"/>`
      }
    }
    for (const svg of plots) {
      const move = e => {
        const d = JSON.parse(svg.querySelector('.live').dataset.plot), r = svg.getBoundingClientRect()
        const x = (e.clientX - r.left) / r.width * svg.viewBox.baseVal.width
        finger.value = Math.round((x - d.x0) / (d.x1 - d.x0) * 60) * 10; draw()
      }
      svg.addEventListener('pointermove', e => { if (e.pointerType === 'mouse' || e.buttons) move(e) })
      svg.addEventListener('pointerdown', move)
    }
    box.addEventListener('input', draw); box.hidden = false; draw()
  }

  const calm = matchMedia('(prefers-reduced-motion: reduce)')
  for (const fig of document.querySelectorAll('.fig[data-ms]')) {
    const { ms, slow } = fig.dataset, lanes = [...fig.querySelectorAll('.runner')].map(g => ({ g, keys: JSON.parse(g.dataset.keys), w: +g.dataset.w }))
    const button = document.createElement('button')
    let raf = 0, start = 0
    const pose = t => { for (const { g, keys, w } of lanes) g.setAttribute('cx', route(at(keys, t), w)) }
    const stop = () => { cancelAnimationFrame(raf); raf = 0; pose(+ms); button.textContent = 'Play again' }
    const tick = now => { start ||= now; const t = (now - start) / slow; if (t >= ms) return stop(); pose(t); raf = requestAnimationFrame(tick) }
    const play = () => { cancelAnimationFrame(raf); start = 0; button.textContent = 'Stop'; raf = requestAnimationFrame(tick) }
    button.type = 'button'; button.className = 'play'; button.textContent = 'Play'
    button.onclick = () => raf ? stop() : play()
    fig.querySelector('.replays').append(button)
    if (!calm.matches) new IntersectionObserver(([e], o) => { if (e.isIntersecting) { o.disconnect(); if (!raf) play() } }, { threshold: .9 }).observe(fig.querySelector('.replays'))
  }

  for (const code of document.querySelectorAll('.listing')) {
    const button = document.createElement('button')
    button.type = 'button'; button.textContent = 'Copy'
    button.onclick = async () => {
      try { await navigator.clipboard.writeText(code.querySelector('code').textContent); button.textContent = 'Copied' }
      catch { getSelection().selectAllChildren(code.querySelector('code')); button.textContent = 'Selected' }
      setTimeout(() => { button.textContent = 'Copy' }, 1600)
    }
    code.firstElementChild.append(button)
  }
}
