// The app's dot field (GlideRemote/TouchField.msl) in the browser: the same
// springs, falloffs and glow, stepped on the CPU and drawn with WebGL2.

export const PALETTE = [[0.36, 0.72, 1], [1, 0.44, 0.74], [1, 0.74, 0.34], [0.44, 0.94, 0.66], [0.7, 0.56, 1]]

const STIFFNESS = 160, DAMPING = 10.5, MAX_SHIFT = 3.5
const REACH = 30, PUSH = 140, PUSH_FALLOFF = 42, DRAG_FALLOFF = 100, MAX_DRAG = 400, FULL_GLOW = 160
const RIPPLE_WIDTH = 2.4, RIPPLE_PUSH = 200, RIPPLE_LIGHT = 0.4

const VERT = `#version 300 es
in vec2 corner; in vec2 center; in vec3 heat;
uniform vec2 view; uniform float ppm, ratio, rest;
out vec2 local; flat out vec4 core; flat out vec3 hue; flat out vec4 shape; flat out float edge;
void main() {
  float peak = max(max(heat.r, heat.g), heat.b), lit = min(peak, 1.0);
  hue = peak > .001 ? heat / peak : vec3(1);
  float hot = lit * lit, glow = lit > 0. ? pow(lit, 1.3) : 0.;
  vec3 tint = mix(vec3(1), hue, min(lit * 1.8, 1.) * (1. - .6 * hot));
  float opacity = mix(rest, 1., lit), radius = (.25 + .29 * lit) * ppm;
  local = corner * (glow > .004 ? 7. : 1.6);
  vec2 ndc = (center * ppm + local * radius) / view * 2. - 1.;
  gl_Position = vec4(ndc.x, -ndc.y, 0, 1);
  core = vec4(tint * (opacity + .6 * hot), opacity);
  shape = vec4(.42 * glow, .18, .06 * glow, .04);
  edge = 1. / max(radius * ratio, .001);
}`
const FRAG = `#version 300 es
precision highp float;
in vec2 local; flat in vec4 core; flat in vec3 hue; flat in vec4 shape; flat in float edge;
out vec4 color;
void main() {
  float d = length(local), c = 1. - smoothstep(1. - edge, 1. + edge, d), q = d * d;
  float g = shape.x * exp(-q * shape.y) + shape.z * exp(-q * shape.w);
  color = vec4(min(core.rgb * c + hue * g, 1.), clamp(core.a * c + g * .5, 0., 1.));
}`

const still = matchMedia('(prefers-reduced-motion: reduce)')

export class DotField {
  /** @param {HTMLCanvasElement} canvas */
  constructor(canvas, { ppm = () => 6, spacing = 2.6, corner = () => 0, rest = 0.17 } = {}) {
    this.canvas = canvas
    this.options = { ppm, spacing, corner, rest }
    this.fingers = new Map()
    this.ripples = []
    this.settled = 0
    this.visible = true
    this.gl = canvas.getContext('webgl2', { premultipliedAlpha: true, antialias: false })
    if (!this.gl) return
    this.#setup()
    new ResizeObserver(() => this.#resize()).observe(canvas)
    new IntersectionObserver(([e]) => { this.visible = e.isIntersecting; if (this.visible) this.wake() }).observe(canvas)
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); this.gl = null })
  }

  #setup() {
    const gl = this.gl, program = gl.createProgram()
    for (const [type, source] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) {
      const shader = gl.createShader(type)
      gl.shaderSource(shader, source); gl.compileShader(shader); gl.attachShader(program, shader)
    }
    gl.linkProgram(program); gl.useProgram(program)
    this.uniform = Object.fromEntries(['view', 'ppm', 'ratio', 'rest'].map(n => [n, gl.getUniformLocation(program, n)]))
    const attribute = (name, size, stride, offset, step) => {
      const at = gl.getAttribLocation(program, name)
      gl.enableVertexAttribArray(at); gl.vertexAttribPointer(at, size, gl.FLOAT, false, stride, offset); gl.vertexAttribDivisor(at, step)
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW)
    attribute('corner', 2, 0, 0, 0)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    attribute('center', 2, 20, 0, 1)
    attribute('heat', 3, 20, 8, 1)
    gl.enable(gl.BLEND)
    gl.blendFuncSeparate(gl.ONE, gl.ONE, gl.ONE, gl.ONE_MINUS_SRC_ALPHA)
  }

  #resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas
    if (!this.gl || !w || !h) return
    const ratio = Math.min(devicePixelRatio || 1, 2)
    this.canvas.width = Math.round(w * ratio); this.canvas.height = Math.round(h * ratio)
    this.ppm = this.options.ppm(w); this.ratio = ratio; this.width = w; this.height = h
    const W = w / this.ppm, H = h / this.ppm, r = this.options.corner(w) / this.ppm
    const cols = Math.floor(W / this.options.spacing), rows = Math.floor(H / this.options.spacing)
    const rest = []
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const x = (i + 0.5) * W / cols, y = (j + 0.5) * H / rows
      const nx = Math.min(Math.max(x, r), W - r), ny = Math.min(Math.max(y, r), H - r)
      if (r && Math.hypot(x - nx, y - ny) > r - 0.75) continue
      rest.push(x, y)
    }
    this.rest = new Float32Array(rest)
    this.count = rest.length / 2
    this.motion = new Float32Array(this.count * 4) // offset, velocity
    this.draw = new Float32Array(this.count * 5)   // position, heat
    this.wake(0)
    this.#render()
  }

  /** Current fingers in CSS pixels. Ones that disappeared after a quick tap ripple. */
  touch(contacts, now = performance.now(), { tap = true } = {}) {
    if (!this.gl || !this.ppm) return
    const seen = new Set()
    for (const { id, x, y } of contacts) {
      seen.add(id)
      const px = x / this.ppm, py = y / this.ppm, f = this.fingers.get(id)
      if (f) {
        const dt = (now - f.last) / 1000
        if (dt > 0.001) {
          const k = Math.min(1, 40 * dt)
          f.vx += ((px - f.x) / dt - f.vx) * k; f.vy += ((py - f.y) / dt - f.vy) * k
        }
        f.x = px; f.y = py; f.last = now
        f.travel = Math.max(f.travel, Math.hypot(px - f.ox, py - f.oy))
      } else {
        const used = new Set([...this.fingers.values()].map(v => v.slot))
        let slot = 0
        while (used.has(slot)) slot++
        this.fingers.set(id, { x: px, y: py, ox: px, oy: py, vx: 0, vy: 0, travel: 0, began: now, last: now, slot, color: PALETTE[slot % PALETTE.length] })
      }
    }
    for (const [id, f] of this.fingers) if (!seen.has(id)) {
      if (tap && now - f.began < 280 && f.travel < 2.5) this.ripple(f.ox * this.ppm, f.oy * this.ppm, 0.7, f.color, now)
      this.fingers.delete(id)
    }
    this.wake()
  }

  ripple(x, y, strength = 0.7, color = PALETTE[0], now = performance.now()) {
    if (!this.ppm) return
    this.ripples.push({ x: x / this.ppm, y: y / this.ppm, color, birth: now, strength })
    if (this.ripples.length > 12) this.ripples.shift()
    this.wake()
  }

  wake(ms = 3500) {
    this.settled = Math.max(this.settled, performance.now() + ms)
    if (!this.frame && this.gl && this.visible) {
      this.before = performance.now()
      this.frame = requestAnimationFrame(t => this.#tick(t))
    }
  }

  #tick(now) {
    this.frame = 0
    if (!this.gl || !this.visible || !this.draw) return
    this.#step(now, Math.min(Math.max((now - this.before) / 1000, 0), 1 / 30))
    this.before = now
    this.#render()
    if (this.fingers.size || this.ripples.length) this.settled = Math.max(this.settled, now + 3500)
    if (now < this.settled) this.frame = requestAnimationFrame(t => this.#tick(t))
  }

  #step(now, dt) {
    const { rest, motion, draw, count } = this
    const rise = 1 - Math.exp(-dt / 0.04), fall = 1 - Math.exp(-dt / 0.55)
    const steps = Math.max(1, Math.ceil(dt * 240)), h = dt / steps
    const fingers = [...this.fingers.values()].map(f => {
      // A finger at rest sends no events, so its last speed has to die away.
      const fade = Math.exp(-Math.max(0, now - f.last - 20) / 50)
      const speed = Math.hypot(f.vx, f.vy) * fade, cap = speed > MAX_DRAG ? MAX_DRAG / speed : 1
      const fast = Math.min(speed / FULL_GLOW, 1), glow = 6 + 2.5 * fast
      return { x: f.x, y: f.y, dx: f.vx * fade * cap, dy: f.vy * fade * cap, glow: glow * glow, light: 0.9 + 0.3 * fast, c: f.color }
    })
    this.ripples = this.ripples.filter(r => now - r.birth <= 450 + 500 * r.strength)
    const ripples = this.ripples.map(r => {
      const left = Math.max(0, 1 - Math.max(0, now - r.birth) / (450 + 500 * r.strength)), far = 12 + 68 * r.strength
      return { x: r.x, y: r.y, radius: 2 + (far - 2) * (1 - left * left), amp: (0.35 + 0.65 * r.strength) * left * left, c: r.color }
    })
    const frozen = still.matches

    for (let i = 0; i < count; i++) {
      const m = i * 4, d = i * 5
      const x = rest[i * 2] + motion[m], y = rest[i * 2 + 1] + motion[m + 1]
      let fx = 0, fy = 0, r = 0, g = 0, b = 0
      for (const f of fingers) {
        const ax = x - f.x, ay = y - f.y, q = ax * ax + ay * ay
        if (q >= REACH * REACH) continue
        const dist = Math.sqrt(q)
        if (dist > 0.01) { const p = PUSH * Math.exp(-q / PUSH_FALLOFF) / dist; fx += ax * p; fy += ay * p }
        const drag = Math.exp(-q / DRAG_FALLOFF)
        fx += f.dx * drag; fy += f.dy * drag
        const l = Math.exp(-q / f.glow) * f.light
        r += f.c[0] * l; g += f.c[1] * l; b += f.c[2] * l
      }
      for (const p of ripples) {
        const ax = x - p.x, ay = y - p.y, dist = Math.hypot(ax, ay), band = (dist - p.radius) / RIPPLE_WIDTH
        if (Math.abs(band) >= 3) continue
        const s = Math.exp(-band * band) * p.amp
        if (dist > 0.01) { fx += ax / dist * RIPPLE_PUSH * s; fy += ay / dist * RIPPLE_PUSH * s }
        r += p.c[0] * RIPPLE_LIGHT * s; g += p.c[1] * RIPPLE_LIGHT * s; b += p.c[2] * RIPPLE_LIGHT * s
      }
      const heat = [r, g, b]
      for (let k = 0; k < 3; k++) {
        const now = draw[d + 2 + k], next = now + (heat[k] - now) * (heat[k] > now ? rise : fall)
        draw[d + 2 + k] = next < 0.0005 ? 0 : next
      }
      if (!frozen) {
        let ox = motion[m], oy = motion[m + 1], vx = motion[m + 2], vy = motion[m + 3]
        for (let s = 0; s < steps; s++) {
          vx += (fx - ox * STIFFNESS - vx * DAMPING) * h; vy += (fy - oy * STIFFNESS - vy * DAMPING) * h
          ox += vx * h; oy += vy * h
        }
        const shift = Math.hypot(ox, oy)
        if (shift > MAX_SHIFT) { ox *= MAX_SHIFT / shift; oy *= MAX_SHIFT / shift }
        motion[m] = ox; motion[m + 1] = oy; motion[m + 2] = vx; motion[m + 3] = vy
      }
    }
  }

  #render() {
    const { gl, rest, motion, draw, count } = this
    if (!count) return
    for (let i = 0; i < count; i++) {
      draw[i * 5] = rest[i * 2] + motion[i * 4]
      draw[i * 5 + 1] = rest[i * 2 + 1] + motion[i * 4 + 1]
    }
    gl.viewport(0, 0, this.canvas.width, this.canvas.height)
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT)
    gl.uniform2f(this.uniform.view, this.width, this.height)
    gl.uniform1f(this.uniform.ppm, this.ppm)
    gl.uniform1f(this.uniform.ratio, this.ratio)
    gl.uniform1f(this.uniform.rest, this.options.rest)
    gl.bufferData(gl.ARRAY_BUFFER, draw, gl.DYNAMIC_DRAW)
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count)
  }
}
