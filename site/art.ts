// The site's pictures: drawn night scenes at public/img/art/<name>.svg, 1600 x 1000. They fill a
// rounded frame edge to edge, with nothing laid on top.
export type Art = 'setup' | 'couch' | 'trackpad' | 'nowifi' | 'keyboard' | 'remote' | 'gestures' | 'ipad' | 'desk' | 'stage' | 'apart' | 'find' | 'safe' | 'permission' | 'glide'

/** One picture. Decorative, since the words beside it say the same. */
export const art = (name: Art) => `<img class="art" src="/img/art/${name}.svg" width="1600" height="1000" loading="lazy" alt="">`

/** Pages with a picture. The rest are set in type alone: better none than one that doesn't fit. */
export const pageArt: Record<string, Art | undefined> = {
  'use-iphone-as-trackpad-for-mac': 'setup', 'control-mac-from-couch': 'couch', 'mac-trackpad-not-working': 'trackpad', 'use-iphone-as-trackpad-without-wifi': 'nowifi', 'use-iphone-as-keyboard-for-mac': 'keyboard', 'trackpad-gestures-on-iphone': 'gestures', 'ipad-as-trackpad-for-mac': 'ipad', 'mac-mini-without-keyboard-or-mouse': 'desk', 'present-from-iphone': 'stage',
  'iphone-cant-find-mac': 'find', 'is-it-safe-to-control-mac-from-phone': 'safe', 'macos-system-app-protection-override': 'permission', 'what-is-glide': 'glide',
  'trackpad-app-vs-remote-desktop': 'apart', 'now-playing-macos-swift': 'remote',
}

const C = '#6ed1ff', P = '#ff70bd', A = '#ffbd57'
const tip = (x: number, y: number, c: string, r = 9) => `<circle cx="${x}" cy="${y}" r="${r * 2.6}" fill="${c}" opacity=".16"/><circle cx="${x}" cy="${y}" r="${r * 1.6}" fill="${c}" opacity=".28"/><circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`
/** A fingertip with the fading trail of where it came from. */
const swipe = (x: number, y: number, dx: number, dy: number, c: string, r = 7) => [.18, .3, .45, .65].map((o, i) => `<circle cx="${x + dx * i / 4}" cy="${y + dy * i / 4}" r="${r * (.45 + i * .13)}" fill="${c}" opacity="${o}"/>`).join('') + tip(x + dx, y + dy, c, r)
/** Small finger diagrams for tables: `{g:three-up}` in markdown. */
const G = (s: string) => `<svg class="finger" viewBox="0 0 64 48" aria-hidden="true"><rect x="1" y="1" width="62" height="46" rx="10" fill="#0b0b0f" stroke="#4a4a58" stroke-width="1.5"/>${s}</svg>`
const ring = (x: number, y: number, r = 11) => `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="${C}" stroke-width="1.6" opacity=".6"/>`
const dot = (x: number, y: number, c: string) => `<circle cx="${x}" cy="${y}" r="5" fill="${c}"/>`
const three = (dx: number, dy: number) => [C, P, A].map((c, i) => swipe(dx ? 32 - dx / 2 : 18 + i * 14, dx ? 11 + i * 13 : 24 - dy / 2, dx, dy, c, 3.4)).join('')
export const fingers: Record<string, string> = {
  slide: G(swipe(14, 32, 34, -16, C, 5)), tap: G(ring(32, 24) + dot(32, 24, C)), twice: G(ring(32, 24) + ring(32, 24, 17) + dot(32, 24, C)), thrice: G(ring(32, 24) + ring(32, 24, 16) + ring(32, 24, 21) + dot(32, 24, C)),
  'two-tap': G(ring(23, 26, 9) + dot(23, 26, C) + ring(42, 22, 9) + dot(42, 22, P)), 'two-slide': G(swipe(24, 40, 0, -28, C, 4) + swipe(40, 37, 0, -28, P, 4)), 'two-side': G(swipe(14, 17, 34, 0, C, 4) + swipe(14, 32, 34, 0, P, 4)),
  drag: G(ring(15, 32, 9) + swipe(15, 32, 34, -16, C, 5)), 'three-up': G(three(0, -26)), 'three-down': G(three(0, 26)), 'three-side': G(three(36, 0)),
}
