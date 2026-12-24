// Draws the two screens for the search results image: one stroke of light that starts on the phone and ends at the Mac's pointer.
//
//   node search-screens.mjs <captures dir>     reads phone-blank.png and mac-spaces.png, writes phone-search.png and mac-search.png
import { readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
const { chromium } = createRequire(process.env.PLAYWRIGHT_FROM ?? import.meta.url)('playwright')
const [caps] = process.argv.slice(2)
const data = async (path, type) => `data:${type};base64,${(await readFile(path)).toString('base64')}`
const pub = new URL('../../site/public/', import.meta.url)
const art = {
  phone: await data(`${caps}/phone-blank.png`, 'image/png'), mac: await data(`${caps}/mac-spaces.png`, 'image/png'),
  wall: await data(new URL('img/wallpaper.webp', pub), 'image/webp'), glider: await data(new URL('glider-white.svg', pub), 'image/svg+xml'),
}
// Each path is a cubic curve in that screen's pixels, from the start of the swipe to its end.
const paths = { phone: [[1010, 2020], [900, 1560], [620, 1260], [-60, 1010]], mac: [[2500, 1640], [2180, 1530], [1800, 1400], [1440, 1090]] }
const browser = await chromium.launch({ channel: 'chrome' })
for (const [kind, width, height] of [['phone', 1320, 2868], ['mac', 3456, 2260]]) {
  const page = await browser.newPage({ viewport: { width, height } })
  await page.setContent(`<style>*{margin:0}canvas{display:block}</style><canvas width=${width} height=${height}></canvas>`)
  await page.evaluate(async ({ kind, width, height, art, p }) => {
    const c = document.querySelector('canvas').getContext('2d')
    const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src })
    const at = t => [0, 1].map(k => (1 - t) ** 3 * p[0][k] + 3 * t * (1 - t) ** 2 * p[1][k] + 3 * t * t * (1 - t) * p[2][k] + t ** 3 * p[3][k])
    const line = Array.from({ length: 400 }, (_, i) => [...at(i / 399), i / 399])
    const light = ({ x0, y0, x1, y1, pitch, small, big, reach, from, ground }) => {
      const strength = t => from + (1 - from) * t
      c.globalCompositeOperation = 'lighter'
      for (const [blur, wide, alpha] of [[reach * .9, reach * 1.1, .55], [reach * .25, reach * .3, .8]]) {
        c.filter = `blur(${blur}px)`
        for (let i = 4; i < 400; i += 4) { c.strokeStyle = `rgba(70,150,255,${alpha * strength(line[i][2])})`; c.lineWidth = wide; c.beginPath(); c.moveTo(line[i - 4][0], line[i - 4][1]); c.lineTo(line[i][0], line[i][1]); c.stroke() }
      }
      c.filter = 'none'; c.globalCompositeOperation = 'source-over'
      for (let y = y0; y <= y1; y += pitch) for (let x = x0; x <= x1; x += pitch) {
        let d = 1e9, t = 0; for (const q of line) { const e = Math.hypot(q[0] - x, q[1] - y); if (e < d) d = e, t = q[2] }
        const a = Math.exp(-((d / reach) ** 2) * 1.6) * strength(t)
        if (a < .02 && !ground) continue
        c.fillStyle = a < .02 ? 'rgba(255,255,255,.2)' : `rgba(${90 + 140 * a},${175 + 70 * a},255,${Math.min(1, .2 + a * 1.3)})`
        c.beginPath(); c.arc(x, y, small + (big - small) * a, 0, 7); c.fill()
      }
    }
    if (kind === 'phone') {
      c.drawImage(await load(art.phone), 0, 0)
      c.save(); c.beginPath(); c.roundRect(51, 555, 1218, 1936, 84); c.clip()
      const g = c.createLinearGradient(0, 555, 0, 2491); g.addColorStop(0, '#1e1e1f'); g.addColorStop(1, '#131314'); c.fillStyle = g; c.fillRect(0, 500, width, 2100)
      light({ x0: 71.5, y0: 575, x1: 1290, y1: 2480, pitch: 47.1, small: 4, big: 21, reach: 175, from: .35, ground: true })
      c.restore(); c.strokeStyle = 'rgba(255,255,255,.16)'; c.lineWidth = 3; c.beginPath(); c.roundRect(51, 555, 1218, 1936, 84); c.stroke()
    } else {
      const wall = await load(art.wall), k = Math.max(width / wall.width, height / wall.height), mac = await load(art.mac)
      c.drawImage(wall, (width - wall.width * k) / 2, (height - wall.height * k) / 2, wall.width * k, wall.height * k)
      c.drawImage(mac, 0, 0, width, 106, 0, 0, width, 106)
      c.fillStyle = 'rgba(0,0,60,.28)'; c.fillRect(0, 106, width, height)
      light({ x0: 30, y0: 140, x1: width, y1: height, pitch: 62, small: 5, big: 26, reach: 215, from: .55, ground: false })
      const size = 980, glider = await load(art.glider)
      c.shadowColor = 'rgba(0,0,40,.55)'; c.shadowBlur = 90; c.shadowOffsetY = 40
      c.drawImage(glider, p[3][0] - size * .60, p[3][1] - size * .55, size, size)
    }
  }, { kind, width, height, art, p: paths[kind] })
  await page.screenshot({ path: `${caps}/${kind}-search.png` }); await page.close()
}
await browser.close()
