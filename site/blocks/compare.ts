// Blocks for the compare pages. Bodies are small `key: value` records so the facts stay in the
// markdown files; this file only knows how to draw them, and how to say them in plain text.
//
//   lineup   a row of real app icons. `apps:` ids, `#id` to jump to a row, `from:` the app being left
//   faceoff  two sides, split by `---`: thing, big, note, and `icon | reason` lines
//   versus   a feature grid. First line: `| id | id`. `# id: heading` starts a group that id wins.
//            Rows: `icon | Feature | cell | cell`. A cell may start with + yes, - no, ~ partly, ? unknown
//   apps     rows of apps, one record each, `# Heading` between groups
//   pick     one row per reason: title, text, apps
//   family   columns, one record each: thing (or none), title, big, text
//   timeline `state | when | what` lines
//   note     first line `icon or thing | title`, then markdown
// The only pictures are real app icons. Glyphs are small and one weight; colour means something.
import { marked } from 'marked'
import type { Blocks } from '../pages.ts'

const store = (id: number) => `https://apps.apple.com/us/app/id${id}`
type Thing = { name: string, short?: string, url?: string, /** Whose icons stand for it; none for things with no app. */ icons?: string[] }

const things: Record<string, Thing> = {
  glide: { name: 'Glide: Trackpad for Mac', short: 'Glide', url: 'https://apps.apple.com/app/id6850888997' },
  'mouse-keyboard': { name: 'Mouse · Keyboard', url: store(1515294700) },
  'kde-connect': { name: 'KDE Connect', url: store(1580245991) },
  'remote-mouse': { name: 'Remote Mouse', url: store(385894596) },
  'remote-mouse-and-keyboard': { name: 'Remote, Mouse and Keyboard', url: store(629019487) },
  'unified-remote': { name: 'Unified Remote', url: store(825534179) },
  'mobile-mouse': { name: 'Mobile Mouse', url: store(289616509) },
  'mobile-mouse-cloud': { name: 'Mobile Mouse Cloud', url: store(356395556) },
  'mobile-mouse-bluetooth': { name: 'Mobile Mouse Bluetooth', url: store(6749246683) },
  'mobile-mouse-usb': { name: 'Mobile Mouse USB', url: store(6759974586) },
  'rowmote-pro': { name: 'Rowmote Pro', url: store(315316036) },
  'wifi-mouse': { name: 'WiFi Mouse', url: store(629552573) },
  screens: { name: 'Screens 5', url: store(1663047912) },
  'jump-desktop': { name: 'Jump Desktop', url: store(364876095) },
  sofatap: { name: 'Sofatap', url: 'https://github.com/chekusu/sofatap' },
  macremote: { name: 'MacRemote', url: 'https://github.com/Eeman1113/MacRemote' },
  iphone: { name: 'iPhone with Glide', short: 'your iPhone', icons: [] },
  magic: { name: 'Magic Trackpad', short: 'a Magic Trackpad', url: 'https://www.apple.com/shop/product/mxk93am/a/magic-trackpad-usb%E2%80%91c-white-multi-touch-surface', icons: [] },
  'trackpad-app': { name: 'Trackpad app', short: 'a trackpad app', icons: ['glide'] },
  'remote-desktop': { name: 'Remote desktop', short: 'remote desktop', icons: ['screens', 'jump-desktop'] },
}
const thing = (id: string) => { const t = things[id]; if (!t) throw new Error(`compare: no app called ${id}`); return t }
const short = (id: string) => thing(id).short ?? thing(id).name
/** Real app icons, always next to the name, so silent. */
const pic = (id: string, size: number) => { const all = (thing(id).icons ?? [id]).map(i => `<img class="c-app" src="/img/apps/${i}.webp" alt="" width="${size}" height="${size}">`); return all.length > 1 ? `<span class="pair">${all.join('')}</span>` : all.join('') }

/** Line icons on a 24 x 24 grid. */
const paths: Record<string, string> = {
  price: '<path d="M3.500 11.500V5a1.500 1.500 0 0 1 1.500-1.500h6.500l9 9-8 8z"/><circle cx="8" cy="8" r="1.200"/>',
  mac: '<rect x="4.500" y="5" width="15" height="10.500" rx="2"/><path d="M2 19h20"/>',
  windows: '<path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z" fill="currentColor" stroke="none"/>',
  linux: '<path d="M12 3c-2.400 0-3.400 1.800-3.400 4.200 0 3.300-3.100 5.300-3.100 9.300 0 2.600 2.700 4 6.500 4s6.500-1.400 6.500-4c0-4-3.100-6-3.100-9.300C15.400 4.800 14.400 3 12 3z"/><path d="M10.500 9.500h3L12 11.500z" fill="currentColor"/><path d="M5 20.500h4M15 20.500h4"/>',
  tv: '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 20.500h8"/>',
  android: '<path d="M4 17a8 8 0 0 1 16 0zM7 6l2 3.500M17 6l-2 3.500"/><path d="M9 13.500h.01M15 13.500h.01"/>',
  phone: '<rect x="6.500" y="2.500" width="11" height="19" rx="3"/><path d="M10.500 5.500h3"/>',
  touch: '<rect x="3" y="5" width="18" height="14" rx="3"/><circle cx="9.500" cy="12.500" r="1.600" fill="currentColor"/><circle cx="14.500" cy="10.500" r="1.600" fill="currentColor"/>',
  swipe: '<path d="M6 20V9M12 20V5M18 20V9"/><path d="M3.500 11.500 6 9l2.500 2.500M9.500 7.500 12 5l2.500 2.500M15.500 11.500 18 9l2.500 2.500"/>',
  pinch: '<path d="M14 10l6-6M15 4h5v5M10 14l-6 6M4 15v5h5"/>',
  play: '<rect x="3" y="4" width="18" height="16" rx="4"/><path d="M10 8.800v6.400l5-3.200z" fill="currentColor"/>',
  wave: '<rect x="8.500" y="5" width="7" height="14" rx="2.200" transform="rotate(12 12 12)"/><path d="M4.500 8a9 9 0 0 0-.5 7M19.500 9a9 9 0 0 1 .5 7"/>',
  watch: '<rect x="6.500" y="7" width="11" height="10" rx="3"/><path d="M9 7l.7-4h4.600L15 7M9 17l.7 4h4.600l.7-4"/>',
  nowifi: '<path d="M3 10a13 13 0 0 1 18 0M7 14.200a7.500 7.500 0 0 1 10 0"/><circle cx="12" cy="18.500" r="1" fill="currentColor"/><path d="M4 4l16 16"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-5 5.500-5 12.500 0 18M12 3c5 5.500 5 12.500 0 18"/>',
  shield: '<path d="M12 3l7.500 2.700V11c0 5-3.200 8.300-7.500 10-4.300-1.700-7.500-5-7.500-10V5.700z"/>',
  safe: '<path d="M12 3l7.500 2.700V11c0 5-3.200 8.300-7.500 10-4.300-1.700-7.500-5-7.500-10V5.700z"/><path d="M8.800 11.800l2.300 2.300 4.200-4.600"/>',
  eye: '<path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12z"/><circle cx="12" cy="12" r="2.600"/>',
  code: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.500 5l-3 14"/>',
  star: '<path d="M12 3.500l2.600 5.400 5.900.8-4.300 4.100 1 5.900-5.200-2.800-5.200 2.800 1-5.900-4.300-4.100 5.900-.8z"/>',
  clock: '<circle cx="12" cy="12" r="8.800"/><path d="M12 7v5.300l3.400 2"/>',
  old: '<path d="M12 3.800 21.500 20h-19z"/><path d="M12 10v4.500M12 17.200h.01"/>',
  key: '<rect x="2.500" y="6.500" width="19" height="11" rx="3"/><path d="M7 12h.01M12 12h.01M17 12h.01" stroke-width="3"/>',
  lock: '<path d="M7.500 10.500V8a4.500 4.500 0 0 1 9 0v2.500"/><rect x="4.500" y="10.500" width="15" height="10" rx="3"/>',
  screen: '<rect x="2.500" y="4" width="19" height="13" rx="2.500"/><path d="M12 17v3.500M8 20.500h8"/>',
  wake: '<path d="M12 3v8M6.500 6.500a8 8 0 1 0 11 0"/>',
  grid: '<rect x="4" y="4" width="6.500" height="6.500" rx="1.800"/><rect x="13.500" y="4" width="6.500" height="6.500" rx="1.800"/><rect x="4" y="13.500" width="6.500" height="6.500" rx="1.800"/><rect x="13.500" y="13.500" width="6.500" height="6.500" rx="1.800"/>',
  keyboard: '<rect x="2.500" y="6" width="19" height="12" rx="2.500"/><path d="M6.500 10h.01M10 10h.01M14 10h.01M17.500 10h.01M8 14h8"/>',
  size: '<path d="M4 9V5a1 1 0 0 1 1-1h4M15 4h4a1 1 0 0 1 1 1v4M20 15v4a1 1 0 0 1-1 1h-4M9 20H5a1 1 0 0 1-1-1v-4"/>',
  click: '<path d="M9 9l11 4-4.700 2.300L13 20z"/><path d="M8 3v2.500M3 8h2.500M4.500 4.500l1.800 1.800"/>',
  login: '<circle cx="12" cy="8" r="4"/><path d="M4.500 20.500c.8-4 3.800-6 7.500-6s6.700 2 7.500 6"/>',
  install: '<path d="M12 3.500v11M7.500 10.500 12 15l4.500-4.500M4 19.500h16"/>',
  noinstall: '<circle cx="12" cy="12" r="8.800"/><path d="M5.800 5.800l12.400 12.400"/>',
  couch: '<path d="M5.500 11V7.500a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2V11M3 12.500a2 2 0 0 1 4 0V14h10v-1.500a2 2 0 0 1 4 0V18H3zM5.500 18v2M18.500 18v2"/>',
  desk: '<path d="M2.500 13h19M5 13v7.500M19 13v7.500"/><rect x="7" y="3.500" width="10" height="6.500" rx="1.500"/><path d="M12 10v3"/>',
  broken: '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M13 5l-2.500 5 4 2.500L11.500 19"/>',
  bag: '<rect x="3.500" y="8" width="17" height="12" rx="3"/><path d="M8.500 8V6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v2M3.500 13h17"/>',
  mini: '<rect x="3" y="8.500" width="18" height="8" rx="3"/><path d="M17.500 12.500h.01M7 16.500v1.500M17 16.500v1.500"/>',
  bluetooth: '<path d="M6.500 7.500l11 9-5.500 4.500V3l5.500 4.500-11 9"/>',
  files: '<path d="M3 18V7a2 2 0 0 1 2-2h4l2.300 2.500H19a2 2 0 0 1 2 2V18a1.500 1.500 0 0 1-1.500 1.500h-15A1.500 1.500 0 0 1 3 18z"/>',
  check: '<path d="M5 12.500l4.500 4.500L19.500 7"/>',
  minus: '<path d="M6 12h12"/>',
}
const icon = (name: string, size = 24) => { if (!paths[name]) throw new Error(`compare: no icon called ${name}`); return `<svg class="c-ico" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.700" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths[name]}</svg>` }
/** What a cell says, as a glyph. The words beside it always carry the meaning too. */
const states = { yes: '<path d="M5 12.500l4.500 4.500L19.500 7"/>', no: '<path d="M7 7l10 10M17 7L7 17"/>', part: '<path d="M5 12h14"/>', unknown: '<path d="M8.500 9a3.500 3.500 0 1 1 5 3.200c-1.100.600-1.500 1.200-1.500 2.300M12 18.500h.01"/>', bad: '<path d="M12 5v8.500M12 18.500h.01"/>' } as const
type State = keyof typeof states
const mark = (s: State, size = 20) => `<svg class="mark ${s}" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="2.300" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${states[s]}</svg>`

const inline = (md: string) => marked.parseInline(md, { async: false })
const lines = (body: string) => body.split('\n').map(l => l.trim()).filter(Boolean)
const cells = (line: string) => line.split('|').map(c => c.trim())
type Rec = { group?: string, pros: string[], cons: string[] } & Record<string, any>
/** Blank-line separated records of `key: value`, plus `+` and `-` lines. `# x` names a group. */
const records = (body: string): Rec[] => {
  let group = ''
  return body.trim().split(/\n\s*\n/).map(part => {
    const r: Rec = { pros: [], cons: [] }
    for (const l of lines(part)) {
      if (l.startsWith('# ')) group = l.slice(2)
      else if (l.startsWith('+ ')) r.pros.push(l.slice(2))
      else if (l.startsWith('- ')) r.cons.push(l.slice(2))
      else r[l.slice(0, l.indexOf(':'))] = l.slice(l.indexOf(':') + 1).trim()
    }
    return { ...r, group }
  }).filter(r => Object.keys(r).length > 3)
}
const list = (s = '') => s.split(',').map(x => x.trim()).filter(Boolean)
const named = (ids: string[]) => ids.map(i => thing(i.replace('#', '')).name).join(', ')
/** Small icon and name. `#id` jumps to that app's row on the same page. */
const chip = (ref: string) => { const id = ref.replace('#', ''), href = ref.startsWith('#') ? `#app-${id}` : thing(id).url; return `<a class="pick-app" href="${href}">${pic(id, 48)}<span>${short(id)}</span></a>` }

const privacy: Record<string, [string, string, string]> = {
  none: ['good', 'safe', 'No data collected'], unlinked: ['mid', 'shield', 'Data not linked to you'], track: ['bad', 'eye', 'Data used to track you'],
}
const platforms = [['Mac', 'mac'], ['Windows', 'windows'], ['Linux', 'linux']] as const

export const blocks: Blocks = {
  lineup: body => {
    const r = records(body)[0], from = r.from as string | undefined
    const one = (ref: string) => { const id = ref.replace('#', ''), inner = `${pic(id, 96)}<span>${short(id)}</span>`; return ref.startsWith('#') ? `<a href="#app-${id}">${inner}</a>` : `<div>${inner}</div>` }
    const row = list(r.apps)
    return {
      html: `<div class="lineup c-wide n${row.length}${from ? ' leaving' : ''}">${from ? `<p class="from">${pic(from, 48)}<span>Leaving ${short(from)}? Six to try.</span></p>` : ''}<ul>${row.map(a => `<li>${one(a)}</li>`).join('')}</ul></div>`,
      text: '',
    }
  },

  faceoff: body => {
    const sides = body.split(/^---$/m).map(part => {
      const ls = lines(part), r = records(ls.filter(l => !l.includes(' | ')).join('\n'))[0]
      return { id: r.thing as string, big: r.big as string, note: (r.note ?? '') as string, with: list(r.with), why: ls.filter(l => l.includes(' | ')).map(cells) }
    })
    return {
      html: `<div class="faceoff c-wide"><div class="ring">${sides.map(s => `<div>${pic(s.id, 128)}<b>${thing(s.id).name}</b>${s.big ? `<strong>${s.big}</strong>` : ''}${s.note ? `<span>${inline(s.note)}</span>` : ''}</div>`).join('')}</div>
<div class="choose">${sides.map(s => `<div><h2>Choose ${short(s.id)} if</h2><ul>${s.why.map(([i, t]) => `<li>${icon(i, 21)}<span>${inline(t)}</span></li>`).join('')}</ul>${s.with.length ? `<div class="with">${s.with.map(chip).join('')}</div>` : ''}</div>`).join('')}</div></div>`,
      text: sides.map(s => `**Choose ${short(s.id)} if** (${[s.big, s.note].filter(Boolean).join(', ')})\n\n${s.why.map(([, t]) => `- ${t}`).join('\n')}`).join('\n\n') + '\n',
    }
  },

  versus: body => {
    const [first, ...rest] = lines(body), ids = cells(first).slice(1), n = ids.length
    const groups: { win?: string, title?: string, rows: string[][] }[] = []
    for (const l of rest) {
      const g = l.match(/^# (?:([a-z-]+): )?(.+)$/)
      if (g) groups.push({ win: g[1], title: g[2], rows: [] })
      else { if (!groups.length) groups.push({ rows: [] }); groups.at(-1)!.rows.push(cells(l)) }
    }
    const kinds: Record<string, State> = { '+': 'yes', '-': 'no', '~': 'part', '?': 'unknown' }
    const strip = (c: string) => c.replace(/^[+\-~?] /, '')
    const cell = (c: string, i: number, win?: string) => { const k = /^[+\-~?] /.test(c) ? kinds[c[0]] : undefined; return `<td role="cell"${ids[i] === win ? ' class="c-win"' : ''}>${n > 2 ? `<span class="who">${pic(ids[i], 20)}${short(ids[i])}</span>` : ''}<span class="val${k ? ` ${k}` : ''}">${k ? mark(k) : ''}<span>${inline(strip(c))}</span></span></td>` }
    const label = (id: string) => { const t = thing(id); return t.url && id !== 'glide' ? `<a href="${t.url}">${t.name}</a>` : id === 'glide' ? 'Glide' : t.name }
    return {
      html: `<table class="versus c-wide c${n}" role="table"><thead role="rowgroup"><tr role="row"><td role="cell"></td>${ids.map(id => `<th role="columnheader" scope="col">${pic(id, 56)}<span>${label(id)}</span></th>`).join('')}</tr></thead>
${groups.map(g => `<tbody role="rowgroup">${g.title ? `<tr class="group" role="row"><th role="rowheader" scope="rowgroup" colspan="${n + 1}"><span>${g.win ? pic(g.win, 30) : ''}${g.title}</span></th></tr>` : ''}
${g.rows.map(([i, f, ...cs]) => `<tr role="row"><th role="rowheader" scope="row"><span>${icon(i, 21)}${f}</span></th>${cs.map((c, k) => cell(c, k, g.win)).join('')}</tr>`).join('\n')}</tbody>`).join('\n')}</table>`,
      text: `| | ${ids.map(id => thing(id).url ? `[${thing(id).name}](${thing(id).url})` : thing(id).name).join(' | ')} |\n|${' --- |'.repeat(n + 1)}\n${groups.flatMap(g => g.rows).map(([, f, ...cs]) => `| ${f} | ${cs.map(strip).join(' | ')} |`).join('\n')}\n${groups.filter(g => g.title).map(g => `\n${g.title}: ${g.rows.map(r => r[1].toLowerCase()).join(', ')}.`).join('\n')}\n`,
    }
  },

  apps: body => {
    const rs = records(body), groups = [...new Set(rs.map(r => r.group))]
    const h = groups[0] ? 'h4' : 'h3'
    const row = (r: Rec) => {
      const t = thing(r.app), [tone, pi, label] = privacy[r.privacy], on = list(r.on), rated = r.rating.match(/^([\d.]+) \((.+)\)$/), stars = rated ? +rated[1] * 20 : 0, old = +r.updated.slice(-4) < 2025
      const extras = on.filter(o => !platforms.some(([p]) => p === o))
      return `<li class="row" id="app-${r.app}">${pic(r.app, 96)}
<div class="say"><${h}><a href="${t.url}">${t.name}</a>${r.app === 'glide' ? '<small>we make this one</small>' : ''}</${h}><p class="best">${inline(r.best)}</p><ul class="pm">${r.pros.map(p => `<li>${icon('check', 18)}<span>${inline(p)}</span></li>`).join('')}${r.cons.map(p => `<li class="con">${icon('minus', 18)}<span>${inline(p)}</span></li>`).join('')}</ul></div>
<dl class="facts"><div class="price"><dt class="sr">Price</dt><dd><b>${r.price}</b>${r.note ? `<span>${r.note}</span>` : ''}</dd></div>
<div class="rate"><dt class="sr">Rating</dt><dd><b>${rated ? rated[1] : 'New'}</b><span class="stars" aria-hidden="true"><span>★★★★★</span><span style="width:${stars.toFixed(1)}%">★★★★★</span></span><span>${rated ? `${rated[2]} ratings` : 'No ratings yet'}</span></dd></div>
<div class="c-on"><dt class="sr">Works with</dt><dd><span class="sr">${on.join(', ')}</span><span aria-hidden="true">${platforms.map(([p, i]) => `<span class="os${on.includes(p) ? '' : ' off'}">${icon(i, 21)}${p}</span>`).join('')}${extras.map(e => `<span class="os">${icon(e === 'TVs' ? 'tv' : 'android', 21)}${e}</span>`).join('')}</span></dd></div>
<div class="priv"><dt class="sr">Privacy label</dt><dd class="${tone}">${icon(pi, 18)}${label}</dd></div>
<div class="when${old ? ' old' : ''}"><dt class="sr">Last update</dt><dd>${icon(old ? 'old' : 'clock', 18)}Updated ${r.updated}</dd></div></dl></li>`
    }
    return {
      html: `<div class="apps c-wide">${groups.map(g => `${g ? `<h3 class="group">${g}</h3>` : ''}<ul>${rs.filter(r => r.group === g).map(row).join('\n')}</ul>`).join('\n')}</div>`,
      text: groups.map(g => (g ? `### ${g}\n\n` : '') + rs.filter(r => r.group === g).map(r => `**[${thing(r.app).name}](${thing(r.app).url})**${r.app === 'glide' ? ' (ours)' : ''}. ${r.best}\n\n- Price: ${r.price}${r.note ? `, ${r.note}` : ''}\n- Works with: ${r.on}\n- Rating: ${r.rating}\n- Last update: ${r.updated}\n- Privacy label: ${privacy[r.privacy][2].toLowerCase()}\n${r.pros.map(p => `- Good: ${p}\n`).join('')}${r.cons.map(p => `- Less good: ${p}\n`).join('')}`).join('\n')).join('\n'),
    }
  },

  pick: body => {
    const rs = records(body)
    return {
      html: `<ul class="picks c-wide">${rs.map(r => `<li><div><h3>${inline(r.title)}</h3><p>${inline(r.text)}</p></div><div class="with">${list(r.apps).map(chip).join('')}</div></li>`).join('\n')}</ul>`,
      text: rs.map(r => `- **${r.title}**: ${named(list(r.apps))}. ${r.text}`).join('\n') + '\n',
    }
  },

  family: body => {
    const rs = records(body)
    return {
      html: `<ul class="family c-wide n${rs.length}">${rs.map(r => `<li>${r.thing ? pic(r.thing, 80) : ''}<h3>${inline(r.title)}</h3>${r.big ? `<p class="cost">${r.big}</p>` : ''}<p>${inline(r.text)}</p></li>`).join('\n')}</ul>`,
      text: rs.map(r => `- **${r.title}**${r.big ? ` (${r.big})` : ''}: ${r.text}`).join('\n') + '\n',
    }
  },

  timeline: body => {
    const rows = lines(body).map(cells)
    return {
      html: `<ol class="timeline">${rows.map(([s, when, what]) => `<li><b>${when}</b><p>${mark(s as State, 22)}<span>${inline(what)}</span></p></li>`).join('')}</ol>`,
      text: rows.map(([, when, what]) => `- **${when}:** ${what}`).join('\n') + '\n',
    }
  },

  note: body => {
    const [head, ...rest] = body.trim().split('\n'), [i, title] = cells(head), md = rest.join('\n').trim()
    return {
      html: `<div class="note">${paths[i] ? icon(i, 24) : pic(i, 64)}<div><h3>${inline(title)}</h3>${marked.parse(md, { async: false })}</div></div>`,
      text: `**${title}**\n\n${md}\n`,
    }
  },
}
