// The Mac trackpad's acceleration, as in GlideHost/TrackpadAcceleration.swift:
// a MacBook Pro's own curve at the default tracking speed.
const RESOLUTION = 400, FRAME_RATE = 67, CURSOR = 96 / 67, POINTS_PER_INCH = 160
const [linear, parabolic, cubic, tangentLinear, tangentRoot] = [62915, 54395, 7864, 465306, 1179648].map(v => v / 65536)

const f = x => linear * x + (parabolic * x) ** 2 + (cubic * x) ** 3
const slope = x => linear + 2 * x * parabolic ** 2 + 3 * x * x * cubic ** 3
const m0 = slope(tangentLinear), b0 = f(tangentLinear) - m0 * tangentLinear
const y1 = m0 * tangentRoot + b0, m1 = 2 * y1 * m0, b1 = y1 * y1 - m1 * tangentRoot

const multiplier = value => {
  const x = value / (RESOLUTION / FRAME_RATE)
  return CURSOR * (x <= tangentLinear ? f(x) : x <= tangentRoot ? m0 * x + b0 : Math.sqrt(m1 * x + b1))
}

/** Mac points moved per phone point, at a finger speed in mm/s. */
export const gain = mmPerSecond => {
  const seen = Math.max(mmPerSecond / 25.4 * RESOLUTION / 120, 0.01) * 2
  return multiplier(seen) / seen * RESOLUTION / POINTS_PER_INCH
}
export const MM_PER_POINT = 25.4 / POINTS_PER_INCH
