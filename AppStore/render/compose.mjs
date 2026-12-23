// Sets the headline over each render and writes the App Store files.
//
//   node compose.mjs <renders dir> <out dir (AppStore)> [phone|pad]     (needs playwright and Chrome)
import { readFile, mkdir } from 'node:fs/promises'
import { createRequire } from 'node:module'
const { chromium } = createRequire(process.env.PLAYWRIGHT_FROM ?? import.meta.url)('playwright')
const [from, to, only] = process.argv.slice(2)
const sets = {
  phone: { dir: 'iphone-6.9', size: [1320, 2868], type: 124, top: 172, words: ['Your iPhone,<br>now a trackpad.', 'Two fingers<br>to scroll.', 'Three up for<br>every window.', 'Pause it from<br>the couch.', 'Finds your Mac<br>by itself.'] },
  pad: { dir: 'ipad-13', size: [2064, 2752], type: 156, top: 150, words: ['Your iPad,<br>now a trackpad.', 'Two fingers<br>to scroll.', 'Three up for<br>every window.', 'Pause it from<br>the couch.', 'Finds your Mac<br>by itself.'] },
}
const names = ['spaces', 'scroll', 'control', 'remote', 'find'], files = ['1-spaces', '2-scroll', '3-mission-control', '4-remote', '5-find']
const data = async (path, type) => `data:${type};base64,${(await readFile(path)).toString('base64')}`
const font = await data(new URL('../../site/public/fonts/funnel-display.woff2', import.meta.url), 'font/woff2')
const browser = await chromium.launch({ channel: 'chrome' })
for (const [kind, { dir, size: [width, height], type, top, words }] of Object.entries(sets)) {
  if (only && only !== kind) continue
  await mkdir(`${to}/${dir}`, { recursive: true })
  for (const [i, name] of names.entries()) {
    const image = await data(`${from}/${kind}-${name}.png`, 'image/png')
    const page = await browser.newPage({ viewport: { width, height } })
    await page.setContent(`<style>@font-face{font-family:F;src:url(${font});font-weight:300 800}*{margin:0}body{width:${width}px;height:${height}px;background:url(${image}) center/100% 100%;overflow:hidden}
      body::before{content:'';position:absolute;inset:0 0 62%;background:linear-gradient(rgb(0 0 4/.55),transparent)}
      h1{position:absolute;inset:${top}px 0 auto;text-align:center;font:600 ${type}px/1.02 F;letter-spacing:-.035em;color:#fff}</style><h1>${words[i]}</h1>`)
    await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(200)
    await page.screenshot({ path: `${to}/${dir}/${files[i]}.jpg`, type: 'jpeg', quality: 93 })
    await page.close()
  }
}
await browser.close()
