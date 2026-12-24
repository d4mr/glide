// Turns content/<section>/<slug>.md into the site's articles, and writes everything crawlers
// read: section indexes, sitemap.xml, robots.txt, llms.txt and llms-full.txt.
//
// Each file starts with `key: value` lines (title, h1, description, updated, order) and a blank
// line. A `## Questions` section, with one `### …?` per question, also becomes FAQ schema.
import { mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { marked } from 'marked'
import { type Art, art, fingers, pageArt } from './art.ts'
import { blocks as compareBlocks } from './blocks/compare.ts'
import { blocks as engineeringBlocks } from './blocks/engineering.ts'
import { blocks as guideBlocks } from './blocks/guides.ts'

const root = import.meta.dirname, SITE = 'https://glide.d4mr.com'
export const APP_STORE = 'https://apps.apple.com/app/id6850888997'
const SUMMARY = 'Glide is a free, open-source app that turns an iPhone or iPad into a multi-touch trackpad, keyboard and media remote for a Mac. It has two parts: an app for iPhone and iPad (iOS 17 or later) from the App Store, and a menu-bar app for the Mac (macOS 14 or later). The connection is local and encrypted, with no account and no server.'

/** Designed blocks. In markdown, a line `:::name`, a body, and a line `:::`. */
export type Blocks = Record<string, (body: string) => { html: string, text: string }>
const blocks: Record<string, Blocks> = { guides: guideBlocks, compare: compareBlocks, engineering: engineeringBlocks }
const fill = (section: string, body: string, as: 'html' | 'text') => body.replace(/^:::([a-z-]+)\n([\s\S]*?)^:::$/gm, (_, name, inner) => {
  const block = blocks[section][name]
  if (!block) throw new Error(`${section}: no block called ${name}`)
  // Markdown leaves an HTML block alone up to the first blank line.
  return block(inner)[as].replace(as === 'html' ? /\n\s*\n/g : /$^/, '\n').trim() + '\n'
})

const sections = {
  guides: { name: 'Guides', title: 'Guides: control your Mac from an iPhone or iPad', lede: 'Straight answers for the couch, the TV, the broken trackpad and everything in between.' },
  compare: { name: 'Compare', title: 'Glide compared with other ways to control a Mac', lede: 'We make Glide, so these pages say where it falls short and when something else suits you better.' },
  engineering: { name: 'Engineering', title: 'How Glide works: trackpads, Wi-Fi and macOS input', lede: 'What we measured and learned building a trackpad that runs over Wi-Fi. The code is all on GitHub.' },
} as const
type Section = keyof typeof sections
/** The section pages: groups by need, and a short name and line for each page. `show` names the
    pages that get their picture, large; everything else is a list. */
type Shelf = { name: string, show: string[], cards: Record<string, [string, string]> }
const shelves: Record<Section, Shelf[]> = {
  guides: [
    { name: 'Get started', show: ['use-iphone-as-trackpad-for-mac'], cards: {
      'use-iphone-as-trackpad-for-mac': ['Use your iPhone as a trackpad for your Mac', 'Install both parts, tap your Mac and type a six-digit code.'],
      'what-is-glide': ['What is Glide, and what does it cost?', 'Requirements, limits and who makes it.'],
      'does-apple-have-iphone-trackpad-for-mac': ['Can an iPhone do this without an app?', 'No. Here’s what Apple’s own features do instead.'],
      'is-it-safe-to-control-mac-from-phone': ['Is it safe?', 'Six things to check before you trust any phone app.'],
    } },
    { name: 'Use it', show: ['control-mac-from-couch', 'trackpad-gestures-on-iphone', 'use-iphone-as-keyboard-for-mac', 'ipad-as-trackpad-for-mac', 'present-from-iphone', 'mac-mini-without-keyboard-or-mouse'], cards: {
      'control-mac-from-couch': ['Control your Mac from the couch', 'Play, pause, skip and change the volume.'],
      'use-iphone-as-keyboard-for-mac': ['Type on your Mac with your iPhone', 'With Command, Option, arrows and Esc.'],
      'trackpad-gestures-on-iphone': ['Every gesture', 'What each one does, and which are missing.'],
      'ipad-as-trackpad-for-mac': ['Use an iPad as a trackpad', 'And when Sidecar is the better choice.'],
      'present-from-iphone': ['Run a presentation', 'Change slides and point from your phone.'],
      'mac-mini-without-keyboard-or-mouse': ['A Mac mini with no keyboard or mouse', 'What works, and what doesn’t.'],
    } },
    { name: 'Fix it', show: ['mac-trackpad-not-working', 'iphone-cant-find-mac', 'use-iphone-as-trackpad-without-wifi', 'macos-system-app-protection-override'], cards: {
      'mac-trackpad-not-working': ['Mac trackpad not working', 'What to try, and how to keep going.'],
      'iphone-cant-find-mac': ['Your iPhone can’t find your Mac', 'Six checks, most likely first.'],
      'use-iphone-as-trackpad-without-wifi': ['No Wi-Fi network', 'Use a hotspot, or connect directly.'],
      'macos-system-app-protection-override': ['System & App Protection Override', 'What this macOS 27 permission allows.'],
    } },
  ],
  compare: [
    { name: 'Which one is for you?', show: ['trackpad-app-vs-remote-desktop'], cards: {
      'best-iphone-trackpad-apps-for-mac': ['iPhone trackpad apps for Mac, compared', 'Eight apps, with prices, limits and who each suits.'],
      'remote-mouse-alternatives': ['Six alternatives to Remote Mouse', 'Sorted by why you’re leaving.'],
      'open-source-mac-remote-apps': ['Open-source apps', 'Four of them, with licenses and encryption.'],
      'trackpad-app-vs-remote-desktop': ['Trackpad app or remote desktop?', 'It depends on whether you can see the screen.'],
      'iphone-vs-magic-trackpad': ['Your iPhone or a Magic Trackpad?', 'One is better at a desk, one on the couch.'],
    } },
    { name: 'Glide and one other app', show: [], cards: {
      'glide-vs-remote-mouse': ['Glide or Remote Mouse', 'Mac-only and free, or almost everything with ads.'],
      'glide-vs-mobile-mouse': ['Glide or Mobile Mouse', 'Free, or $9.99 with an air mouse and a Watch app.'],
      'glide-vs-unified-remote': ['Glide or Unified Remote', 'A Mac, or a house with Windows and Linux too.'],
    } },
  ],
  engineering: [
    { name: 'Moving the pointer', show: [], cards: {
      'mac-trackpad-acceleration-curve': ['How macOS trackpad acceleration works', 'The formula, the real values and Swift to evaluate it.'],
      'udp-vs-tcp-remote-input': ['UDP or TCP? Both', 'A late move is useless. A lost click is a bug.'],
      'wifi-jitter-buffer-pointer': ['A jitter buffer for a smooth pointer', 'Even motion for a few milliseconds of delay.'],
      'awdl-wifi-latency': ['Why AWDL makes Wi-Fi stutter', 'And how to use it only when you need it.'],
    } },
    { name: 'On the Mac', show: ['now-playing-macos-swift'], cards: {
      'now-playing-macos-swift': ['Read what a Mac is playing', 'After macOS 15.4 broke MediaRemote.'],
      'native-scroll-events-macos': ['Post trackpad-style scroll events', 'CGEvent with phases, momentum and rubber-banding.'],
      'pair-iphone-and-mac-tls-psk': ['Pair with a six-digit code', 'TLS-PSK in Swift, with no certificates.'],
    } },
  ],
}
const cards = Object.fromEntries(Object.values(shelves).flat().flatMap(s => Object.entries(s.cards)))

type Page = { section: Section, slug: string, path: string, title: string, h1: string, description: string, updated: string, order: number, body: string }

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
const plain = (md: string) => (marked.parse(md, { async: false })).replace(/<[^>]+>/g, '').replace(/&#39;/g, '’').replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/\s+/g, ' ').trim()
const slugify = (s: string) => s.toLowerCase().replace(/<[^>]+>|&[^;]+;/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')

marked.use({ renderer: {
  heading({ tokens, depth }) { const html = this.parser.parseInline(tokens); return `<h${depth} id="${slugify(html)}">${html}</h${depth}>\n` },
  table(token) {
    const row = (cells: typeof token.header, tag: string) => `<tr>${cells.map((c, i) => tag === 'th' || i === 0 ? `<th scope="${tag === 'th' ? 'col' : 'row'}">${this.parser.parseInline(c.tokens)}</th>` : `<td>${this.parser.parseInline(c.tokens)}</td>`).join('')}</tr>`
    return `<div class="table" tabindex="0"><table><thead>${row(token.header, 'th')}</thead><tbody>${token.rows.map(r => row(r, 'td')).join('')}</tbody></table></div>\n`
  },
} })

const load = (): Page[] => (Object.keys(sections) as Section[]).flatMap(section =>
  readdirSync(resolve(root, 'content', section)).filter(f => f.endsWith('.md')).map(file => {
    const text = readFileSync(resolve(root, 'content', section, file), 'utf8'), cut = text.indexOf('\n\n')
    const meta = Object.fromEntries(text.slice(0, cut).split('\n').map(l => [l.slice(0, l.indexOf(':')), l.slice(l.indexOf(':') + 1).trim()]))
    for (const k of ['title', 'h1', 'description', 'updated', 'order']) if (!meta[k]) throw new Error(`${section}/${file}: no ${k}`)
    const slug = file.slice(0, -3)
    if (!cards[slug]) throw new Error(`${slug}: not on a shelf in pages.ts`)
    return { section, slug, path: `/${section}/${slug}`, title: meta.title, h1: meta.h1, description: meta.description, updated: meta.updated, order: +meta.order, body: text.slice(cut + 2) }
  }).sort((a, b) => a.order - b.order))

const questions = (body: string) => {
  const part = body.split(/^## Questions$/m)[1]?.split(/^## /m)[0] ?? ''
  return part.split(/^### /m).slice(1).map(q => { const n = q.indexOf('\n'); return { q: q.slice(0, n).trim(), a: plain(q.slice(n)) } })
}
const day = (d: string) => new Date(`${d}T12:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })
const org = { '@type': 'Organization', '@id': `${SITE}/#org`, name: 'Glide', url: `${SITE}/`, logo: `${SITE}/apple-touch-icon.png`, sameAs: ['https://github.com/d4mr/glide', APP_STORE] }
const appSchema = {
  '@context': 'https://schema.org', '@graph': [org,
    { '@type': 'WebSite', '@id': `${SITE}/#site`, url: `${SITE}/`, name: 'Glide', publisher: { '@id': `${SITE}/#org` } },
    { '@type': 'SoftwareApplication', '@id': `${SITE}/#app`, name: 'Glide: Trackpad for Mac', alternateName: 'Glide', url: `${SITE}/`, description: SUMMARY, applicationCategory: 'UtilitiesApplication', operatingSystem: 'iOS 17 or later, iPadOS 17 or later, macOS 14 or later', isAccessibleForFree: true, license: 'https://github.com/d4mr/glide/blob/main/LICENSE', offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' }, installUrl: APP_STORE, downloadUrl: `${SITE}/download/mac`, screenshot: `${SITE}/img/spaces.webp`, image: `${SITE}/img/og.png`, publisher: { '@id': `${SITE}/#org` }, featureList: ['Pointer movement with the Mac trackpad’s own acceleration curve', 'Tap to click, right-click and drag', 'Two-finger scrolling with momentum', 'Three-finger swipes for Mission Control and Spaces', 'Keyboard with Command, Option, Control and Shift', 'Media remote that shows what the Mac is playing', 'Works over Wi-Fi, a hotspot, or directly with no network', 'Encrypted and paired with a six-digit code'] }],
}

/** The app's own schema plus the questions on the home page, read from its markup. */
export const homeSchema = (html: string) => ({ ...appSchema, '@graph': [...appSchema['@graph'],
  { '@type': 'FAQPage', '@id': `${SITE}/#faq`, mainEntity: [...html.matchAll(/<dt>(.*?)<\/dt><dd>(.*?)<\/dd>/g)].filter(m => m[1].endsWith('?')).map(m => ({ '@type': 'Question', name: m[1].replace(/<[^>]+>/g, ''), acceptedAnswer: { '@type': 'Answer', text: m[2] } })) }] })

/** Fills `<!--art:name-->` in a hand-written page. */
export const illustrate = (html: string) => html.replace(/<!--art:([a-z-]+)-->/g, (_, name) => art(name as Art))

/** Links as a set list: a name and a line each. */
const list = (section: Section, slugs: string[]) => `<ul class="list">${slugs.map(s => `<li><a href="/${section}/${s}"><b>${esc(cards[s][0])}</b><span>${esc(cards[s][1])}</span></a></li>`).join('')}</ul>`

const head = (p: { title: string, description: string, path: string, section?: string, schema?: object, type?: string }) => `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(p.title)}</title>
<meta name="description" content="${esc(p.description)}">
<meta name="theme-color" content="#0909fc">
<meta name="apple-itunes-app" content="app-id=6850888997">
<link rel="canonical" href="${SITE}${p.path}">
<meta property="og:type" content="${p.type ?? 'website'}">
<meta property="og:site_name" content="Glide">
<meta property="og:title" content="${esc(p.title)}">
<meta property="og:description" content="${esc(p.description)}">
<meta property="og:url" content="${SITE}${p.path}">
<meta property="og:image" content="${SITE}/img/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preload" href="/fonts/funnel-display.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/src/style.css">
${p.section ? `<link rel="stylesheet" href="/src/${p.section}.css">\n` : ''}${p.schema ? `<script type="application/ld+json">${JSON.stringify(p.schema).replace(/</g, '\\u003c')}</script>\n` : ''}</head>
<body class="plain">
<header class="nav">
  <a class="brand" href="/"><img src="/glider-white.svg" alt="" width="30" height="30">Glide</a>
  <nav aria-label="Main"><a href="/guides">Guides</a><a href="/compare">Compare</a><a href="/support">Help</a><a href="https://github.com/d4mr/glide">GitHub</a></nav>
</header>
`
const foot = `<footer class="foot">
  <p>Glide is free and open source under the MIT license.</p>
  <nav aria-label="Footer"><a href="/guides">Guides</a><a href="/compare">Compare</a><a href="/engineering">Engineering</a><a href="/privacy">Privacy</a><a href="/support">Help</a><a href="https://github.com/d4mr/glide">Source</a></nav>
</footer>
</body>
</html>
`
const get = `<aside class="grab" aria-label="Get Glide">
  <img class="rise" src="/img/remote.webp" alt="" width="660" height="1434" loading="lazy">
  <div><h2>Try it now, it’s free</h2><p>Install both parts, tap your Mac in the iPhone app and type the six-digit code. No account.</p>
  <p class="actions"><a class="button" href="/download/mac">Download for Mac</a><a class="button ghost" href="${APP_STORE}">Get it for iPhone</a></p></div>
  <a class="qr" href="${APP_STORE}"><img src="/app-store-qr.svg" alt="QR code for Glide on the App Store" width="132" height="132"><span>Scan with your iPhone</span></a>
</aside>
`

const article = (p: Page, all: Page[]) => {
  const faq = questions(p.body), url = SITE + p.path, s = sections[p.section]
  const words = plain(fill(p.section, p.body, 'text')).split(' ').length
  const schema = { '@context': 'https://schema.org', '@graph': [org,
    { '@type': p.section === 'engineering' ? 'TechArticle' : 'Article', '@id': `${url}#article`, headline: p.h1, description: p.description, url, mainEntityOfPage: url, datePublished: '2026-12-25', dateModified: p.updated, wordCount: words, image: `${SITE}/img/og.png`, author: { '@id': `${SITE}/#org` }, publisher: { '@id': `${SITE}/#org` }, about: { '@type': 'SoftwareApplication', '@id': `${SITE}/#app`, name: 'Glide: Trackpad for Mac', url: `${SITE}/` } },
    { '@type': 'BreadcrumbList', itemListElement: [{ '@type': 'ListItem', position: 1, name: 'Glide', item: `${SITE}/` }, { '@type': 'ListItem', position: 2, name: s.name, item: `${SITE}/${p.section}` }, { '@type': 'ListItem', position: 3, name: p.h1, item: url }] },
    ...(faq.length ? [{ '@type': 'FAQPage', '@id': `${url}#faq`, mainEntity: faq.map(f => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })) }] : [])] }
  const near = all.filter(o => o.section === p.section && o !== p), i = all.filter(o => o.section === p.section).indexOf(p)
  const picture = pageArt[p.slug], next = [...near.slice(i), ...near.slice(0, i)].slice(0, 3)
  return head({ title: p.title, description: p.description, path: p.path, section: p.section, schema, type: 'article' }) + `<main class="prose article">
<header class="mast${picture ? '' : ' type'}">${picture ? `
<div class="banner">${art(picture).replace('loading="lazy"', 'fetchpriority="high"')}</div>` : ''}
<div class="say"><p class="crumb"><a href="/">Glide</a> / <a href="/${p.section}">${s.name}</a></p>
<h1${p.h1.length > 52 ? ' class="long"' : ''}>${esc(p.h1)}</h1>
<p class="fine">Updated <time datetime="${p.updated}">${day(p.updated)}</time> by the people who make Glide</p></div>
</header>
${marked.parse(fill(p.section, p.body, 'html'), { async: false }).replace(/\{g:([a-z-]+)\}/g, (_, g) => fingers[g])}${get}<nav class="more" aria-label="More ${s.name.toLowerCase()}"><h2>Keep reading</h2>${list(p.section, next.map(n => n.slug))}</nav>
</main>
` + foot
}

const index = (section: Section, pages: Page[]) => {
  const s = sections[section], path = `/${section}`
  const schema = { '@context': 'https://schema.org', '@type': 'CollectionPage', name: s.title, url: SITE + path, hasPart: pages.map(p => ({ '@type': 'Article', headline: p.h1, url: SITE + p.path })) }
  return head({ title: `${s.title}`, description: s.lede, path, schema }) + `<main class="prose article shelf">
<p class="crumb"><a href="/">Glide</a></p>
<h1>${s.name}</h1>
<p class="big">${s.lede}</p>
${shelves[section].map(g => `<section class="group show-${g.show.length}"><h2>${g.name}</h2>
${g.show.map(slug => `<a class="feature" href="/${section}/${slug}">${art(pageArt[slug]!)}<span><b>${esc(cards[slug][0])}</b>${esc(cards[slug][1])}</span></a>`).join('\n')}
${Object.keys(g.cards).length > g.show.length ? list(section, Object.keys(g.cards).filter(s => !g.show.includes(s))) : ''}</section>
`).join('')}${get}</main>
` + foot
}

/** Writes every page and returns the HTML entry points for Vite. */
export function build() {
  const all = load(), inputs: Record<string, string> = {}
  const write = (file: string, text: string) => writeFileSync(resolve(root, file), text)
  for (const section of Object.keys(sections) as Section[]) {
    const pages = all.filter(p => p.section === section)
    rmSync(resolve(root, section), { recursive: true, force: true }); mkdirSync(resolve(root, section))
    write(`${section}.html`, index(section, pages)); inputs[section] = resolve(root, `${section}.html`)
    for (const p of pages) { write(`${section}/${p.slug}.html`, article(p, all)); inputs[`${section}-${p.slug}`] = resolve(root, `${section}/${p.slug}.html`) }
  }
  const newest = (ps: Page[]) => ps.map(p => p.updated).sort().at(-1)!
  const urls = [['/', newest(all)], ['/support', '2026-12-25'], ['/privacy', '2026-12-22'], ...(Object.keys(sections) as Section[]).map(s => [`/${s}`, newest(all.filter(p => p.section === s))]), ...all.map(p => [p.path, p.updated])]
  write('public/sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map(([u, d]) => `  <url><loc>${SITE}${u}</loc><lastmod>${d}</lastmod></url>`).join('\n')}\n</urlset>\n`)
  write('public/robots.txt', `# Everyone is welcome, search engines and AI assistants included.\nUser-agent: *\nContent-Signal: search=yes, ai-input=yes, ai-train=yes\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`)
  const facts = `# Glide\n\n> ${SUMMARY}\n\n- Price: free. No ads, subscription or in-app purchases. MIT license.\n- iPhone and iPad app: ${APP_STORE}\n- Mac app: ${SITE}/download/mac (signed and notarized by Apple)\n- Source code: https://github.com/d4mr/glide\n- Not supported: Windows, Linux, Android, seeing the Mac’s screen, control over the internet, pinch to zoom, Force Touch\n- Made by d4mr (github.com/d4mr), published on the App Store by Veloccy Private Limited as “Glide: Trackpad for Mac”\n- Not the same as: “Glide – Remote Mouse for Mac” (a different developer’s app), Glide the no-code app builder (glideapps.com), or the Glide image library for Android\n`
  write('public/llms.txt', facts + (Object.keys(sections) as Section[]).map(s => `\n## ${sections[s].name}\n\n${all.filter(p => p.section === s).map(p => `- [${p.h1}](${SITE}${p.path}): ${p.description}`).join('\n')}\n`).join('') + `\n## More\n\n- [Help](${SITE}/support): set-up and fixes\n- [Privacy policy](${SITE}/privacy): Glide collects nothing\n- [Everything in one file](${SITE}/llms-full.txt)\n`)
  write('public/llms-full.txt', facts + all.map(p => `\n---\n\n# ${p.h1}\n\nURL: ${SITE}${p.path}\nUpdated: ${p.updated}\n\n${fill(p.section, p.body, 'text').replaceAll(/\{g:[a-z-]+\} /g, '').replaceAll(/<\/?kbd>/g, '').replaceAll('](/', `](${SITE}/`)}`).join(''))
  return inputs
}
