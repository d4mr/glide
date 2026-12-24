<div align="center">

<a href="https://glide.d4mr.com"><img src=".github/readme/hero.webp" width="880" alt="Glide on an iPhone in front of a MacBook. A finger’s trail on the phone carries on as the pointer on the Mac."></a>

# Glide

**Turn your iPhone into a trackpad for your Mac.**

Point, click, scroll and type from the phone in your hand. It feels like the
built-in trackpad because it uses the built-in trackpad's own acceleration curve.

<a href="https://apps.apple.com/app/id6850888997"><img src=".github/readme/app-store.svg" height="48" alt="Download on the App Store"></a>&nbsp;&nbsp;
<a href="https://glide.d4mr.com/download/mac"><img src=".github/readme/mac.svg" height="48" alt="Download Glide for Mac"></a>

[![Latest Mac release](https://img.shields.io/github/v/release/d4mr/glide?label=Mac&color=0909fc)](https://github.com/d4mr/glide/releases/latest)
[![App Store version](https://img.shields.io/itunes/v/6850888997?label=iPhone%20and%20iPad&color=0909fc)](https://apps.apple.com/app/id6850888997)
[![macOS 14 or later](https://img.shields.io/badge/macOS-14%2B-555)](#requirements)
[![iOS 17 or later](https://img.shields.io/badge/iOS-17%2B-555)](#requirements)
[![MIT license](https://img.shields.io/github/license/d4mr/glide?label=license&color=555)](LICENSE)

[Website](https://glide.d4mr.com) · [Set-up guide](https://glide.d4mr.com/guides/use-iphone-as-trackpad-for-mac) · [All guides](https://glide.d4mr.com/guides) · [Compare with other apps](https://glide.d4mr.com/compare) · [How it was built](https://glide.d4mr.com/engineering)

<img src=".github/readme/spaces.webp" width="19%" alt="Your iPhone, now a trackpad: three fingers on the glowing dots">
<img src=".github/readme/scroll.webp" width="19%" alt="Two fingers to scroll">
<img src=".github/readme/mission-control.webp" width="19%" alt="Three fingers up to see every window">
<img src=".github/readme/remote.webp" width="19%" alt="Pause what’s playing from the couch">
<img src=".github/readme/find.webp" width="19%" alt="Finds your Mac by itself">

</div>

---

## What it is

Glide is two small native apps:

- **Glide (iOS)**: a trackpad surface, keyboard and media remote for your iPhone.
- **Glide (macOS)**: a menu-bar utility that receives the gestures and drives
  the real pointer and keyboard.

No accounts, no cloud, no IP addresses to copy. The Mac advertises itself over
Bonjour, the phone finds it, you type the 6-digit code once, and from then on
the phone reconnects by itself.

## Install

- **Mac**: download it from [glide.d4mr.com](https://glide.d4mr.com) or
  [Releases](../../releases), open it and drag Glide to Applications. It is
  signed with a Developer ID and notarized by Apple, and updates itself
  (Sparkle) from this repo's releases.
- **iPhone and iPad**: download it from the
  [App Store](https://apps.apple.com/app/id6850888997).

On first launch the Mac asks to let Glide control the computer. On macOS 27
this shows up as **System & App Protection Override**: choose **Override
System Protections**. "Choose Apps" would limit Glide to a list of apps, and a
trackpad has to work in whatever is in front, including Finder, the Dock and
Mission Control. Glide only ever *sends* pointer, keyboard and media-key
events; it never reads the screen, your windows or your keystrokes.

## Features

- 🖱️ **Feels like the real trackpad.** Pointer acceleration is the Mac
  trackpad's own curve, read live from the trackpad driver and evaluated with
  Apple's open-source algorithm. It follows your Trackpad speed setting.
- ⚡ **Low latency.** Motion rides encrypted UDP; a 7-byte packet per touch
  sample; Wi-Fi voice-class priority. See [How it works](#how-it-works).
- 👆 **Tap to click**, double and triple tap for double and triple click,
  two-finger tap to right-click, tap-and-a-half to drag
- ✌️ **Two-finger scroll** on the trackpad's own scroll curve, posted as real
  scroll gestures with Mac-side momentum: rubber-banding, swipe back and
  forward between pages, and touching the glass stops a coast
- 🖐️ **Three-finger swipes**: up for Mission Control, down for App Exposé,
  left and right to switch Spaces
- ⌨️ **Full keyboard** with sticky ⌘ ⌥ ⌃ ⇧ for shortcuts (⌘C, ⌘Space, ⌘Tab…),
  arrows, esc, tab, forward delete
- 🎵 **Remote mode**: what the Mac is playing, play/pause, next/previous,
  volume and mute
- 📡 **Works without a network**: with no Wi-Fi in common, the two talk
  directly (see [How it works](#how-it-works))
- 📱 **Several phones at once** on one Mac
- 🔁 **Auto-reconnect** to the last Mac on launch, on return to the app, and
  after a drop
- 🔒 **Encrypted and paired** with a 6-digit code (TLS / DTLS pre-shared key)
- 🌙 Liquid Glass on iOS 26 and later

## Requirements

- macOS 14 (Sonoma) or later
- iOS 17 or later
- iPhone and Mac on the same Wi-Fi network, on the iPhone's hotspot, or just
  close together with Wi-Fi switched on
- To build: Xcode 26 or later (built on Xcode 27)

## Build & run

```bash
git clone https://github.com/d4mr/glide.git
cd glide
open Glide.xcodeproj
```

| Scheme        | Target  | Run on      |
| ------------- | ------- | ----------- |
| `GlideHost`   | macOS   | Your Mac    |
| `GlideRemote` | iOS     | Your iPhone |

The project is signed with team `9QP4FT89XV`. To build your
own, change the team and the bundle IDs (`com.d4mr.glide`,
`com.d4mr.glide.mac`) to yours.

Both apps use [Shared/AppIcon.icon](Shared/AppIcon.icon). Open it in Icon
Composer to preview appearances, or edit the wing, wake, and ripples in
its `Assets` folder as SVGs. Xcode generates the platform icons at build time.

Releases: bump `MARKETING_VERSION` and `CURRENT_PROJECT_VERSION`, commit, then
`Tools/release.sh` archives, signs with the Developer ID, notarizes, staples,
signs the update for Sparkle, writes `appcast.xml` and publishes the GitHub
release. The script header lists what the release Mac needs.

## Gestures

<div align="center">
<img src="site/public/img/art/gestures.svg" width="720" alt="Three fingertips on glowing dots, each sending off a paper plane">
</div>

| Gesture                       | Action                 |
| ----------------------------- | ---------------------- |
| One finger move               | Move pointer           |
| One finger tap                | Left click             |
| Two finger tap                | Right click            |
| Two finger drag               | Scroll (with momentum) |
| Double-tap, then drag         | Click and drag         |
| Three finger swipe up / down  | Mission Control / App Exposé |
| Three finger swipe left / right | Next / previous Space |
| ⌨️ button                     | Keyboard + modifier bar |

## How it works

```
┌──────────────────┐   Bonjour _glide._tcp (discover)    ┌──────────────────┐
│   Glide  (iOS)   │                                     │  Glide  (macOS)  │
│                  │ ── control: TLS/TCP ──────────────▶ │                  │
│  TrackpadSurface │    hello, clicks, keys, text        │  TouchpadServer  │
│  KeyboardCapture │ ── motion: DTLS/UDP ──────────────▶ │  MotionEngine    │
│                  │    moves, scrolls (7 bytes each)    │  EventInjector   │
└──────────────────┘                                     └───────┬──────────┘
                                                                 │ CGEvent
                                                                 ▼
                                                    macOS pointer & keyboard
```

- **Two channels, one key.** Clicks, keys and text use TLS over TCP, so they
  always arrive, in order. Pointer motion uses DTLS over UDP: a lost packet
  costs one frame of movement instead of stalling everything behind it while
  TCP retransmits. Button down/up are sent on both and deduplicated, so a drag
  starts in step with the motion. Both are keyed by the pairing code.
- **Lean wire format** (`Shared/GlideProtocol.swift`). No length prefix on the
  hot path: a one-byte tag decides the size. A move is 7 bytes (deltas in
  1/16 pt plus a 16-bit sample clock), a click is 1. One frame's touch
  samples share a datagram.
- **Trackpad acceleration** (`GlideHost/TrackpadAcceleration.swift`). Finger
  travel is converted into the trackpad's units (400 counts/inch at 120 Hz)
  and run through the curve macOS uses for the built-in trackpad. Because the
  phone is about half as wide, the speed the curve sees is boosted (2× by
  default, adjustable). Slow movement stays at exact trackpad parity.
- **Shared network first, direct link when there isn't one.** AWDL (Apple's
  peer-to-peer Wi-Fi) shares the radio with your network by hopping channels,
  which stalled packets by 50–100 ms in testing, even while idle. Going
  through the router costs about 2 ms. So the Mac accepts direct connections
  (`_glide-nearby._tcp`) only while it isn't on Wi-Fi itself, or for a minute
  after you open its menu with no phone connected. The phone looks for them
  after two seconds without a connection. A hotspot counts as a shared network.
  A direct link sleeps within seconds of going quiet, so the Mac keeps a
  trickle of traffic on it while a phone is connected.
- **Now Playing** (`GlideHost/NowPlaying.swift`). macOS only tells Apple's own
  programs what's playing, so the Mac asks through `osascript`, and only while
  a phone has the Remote tab open. If that ever stops working, the phone shows
  a plain play/pause button.
- **Optional smoothing** (`GlideHost/MotionPlayout.swift`). A jitter buffer
  that replays motion at the pace it was drawn, using the sample clock. Off by
  default; turn it on in the menu if your Wi-Fi is choppy.
- **Diagnostics.** While motion flows the host logs network lateness every
  2 s:
  `log stream --level info --predicate 'subsystem == "com.d4mr.glide.mac"'`

## Project layout

```
Glide.xcodeproj
Shared/      GlideProtocol.swift   wire format (both apps)
             GlideSecurity.swift   TLS/DTLS pairing parameters
             AppIcon.icon          shared vector artwork
GlideHost/   macOS menu-bar app    server, motion engine, acceleration, injection
GlideRemote/ iOS app               trackpad, keyboard, remote, discovery, demo
site/        glide.d4mr.com        landing page, privacy policy, help
Tools/       release.sh            macOS release script
             release-ios.sh        iPhone upload to App Store Connect
AppStore/    listing.md            App Store text, review notes, screenshots
```

## Privacy & security

- **Encrypted and paired.** Both channels use a pre-shared key derived (HKDF)
  from the 6-digit code shown on the Mac, with an ephemeral key exchange on
  top (`TLS_ECDHE_PSK_WITH_CHACHA20_POLY1305_SHA256`), so recorded traffic
  can't be decrypted later even with the code. A device without the code
  fails the handshake. Changing the code disconnects everyone.
- **Guessing is slow** (`GlideHost/WrongCodeLimit.swift`). A device gets five
  wrong codes, then one more every 30 seconds, and all devices that haven't
  paired share a second limit.
- **Local only.** Glide talks only to devices on your local network or right
  next to it, and sends nothing to the internet.
- **Nothing collected.** No analytics, no accounts, no third-party SDKs on the
  phone. The full policy is at [glide.d4mr.com/privacy](https://glide.d4mr.com/privacy).
- **Not sandboxed (Mac), for now.** Posting input events, reading the trackpad's
  curves and accepting connections all work inside the App Sandbox (checked on
  macOS 27.3), but self-updating with Sparkle and the relaunch after the
  permission is granted are built for a normal app. The host asks only for the
  right to post input events, not full Accessibility.

## Credits

The trackpad's dot field is inspired by
[Receptor](https://github.com/flewgg/Receptor) (MIT, © 2026 Flew).

## Roadmap

- [x] Encrypted PIN pairing (TLS-PSK)
- [x] Momentum & inertial scrolling
- [x] Auto-reconnect to the last Mac
- [x] Media & volume keys
- [x] Multiple simultaneous remotes
- [x] Low-latency UDP motion channel
- [x] Mac trackpad acceleration curve
- [ ] Pinch to zoom, smart zoom
- [ ] Pressure / force-click
- [ ] Choose the device name shown on the Mac

## License

MIT, see [LICENSE](LICENSE).
