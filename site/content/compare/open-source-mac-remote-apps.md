title: Open-source apps to control a Mac from an iPhone (2026)
h1: Open-source apps that control a Mac from an iPhone
description: Glide, KDE Connect, Sofatap and MacRemote: licenses, encryption, how you install each one on an iPhone, and which to choose. Written by the makers of Glide.
updated: 2026-12-25
order: 8

Two open-source apps for this are on the App Store: [Glide](/) for a trackpad that feels like the Mac’s, and KDE Connect for sharing files and the clipboard across many systems. Sofatap and MacRemote are also open source, but take more work to install on an iPhone.

We make Glide. Details come from each project’s own page, checked on 25 December 2026.

| | Glide | KDE Connect | Sofatap | MacRemote |
| --- | --- | --- | --- | --- |
| Source | [GitHub](https://github.com/d4mr/glide) | [KDE Invent](https://invent.kde.org/network/kdeconnect-ios) | [GitHub](https://github.com/chekusu/sofatap) | [GitHub](https://github.com/Eeman1113/MacRemote) |
| On iPhone from | App Store | [App Store](https://apps.apple.com/us/app/id1580245991) | TestFlight | A manual install |
| Computers | Mac | Mac, Windows, Linux | Mac, Windows, Linux | Mac |
| Encrypted | Yes, TLS and DTLS | Yes, TLS | Yes, TLS | Yes |
| Shows the Mac’s screen | No | No | Not checked | Yes |
| Best at | Trackpad and media remote | Files, clipboard, Linux | One app for every computer | Seeing the screen |
| Oldest iOS | 17 | 15 | Not checked | 26.1 |

## Which to choose

- **You have a Mac and want a trackpad:** Glide. It has the Mac’s acceleration, momentum scrolling and three-finger swipes.
- **You have a Linux PC as well:** KDE Connect. It’s a mature project with a large community, and it does far more than pointing.
- **You want to see the Mac’s screen and don’t mind building things:** MacRemote.

## Why open source matters here

A program that can type on your Mac is one you should be able to check. With open source you, or someone you trust, can see what it listens for, how it decides who may connect, and whether it sends anything elsewhere.

It isn’t proof of safety. Code can be public and still have mistakes nobody has noticed. But you don’t have to take a company’s word for it.

If you’d like to see how such an app works, we wrote up the parts that took us longest: [pairing with a six-digit code](/engineering/pair-iphone-and-mac-tls-psk), [reading the trackpad’s acceleration curve](/engineering/mac-trackpad-acceleration-curve) and [sending scroll events that feel native](/engineering/native-scroll-events-macos).

## Questions

### Is there an open-source alternative to Remote Mouse?

Yes. KDE Connect works on the most systems. Glide is the one to try if you only use a Mac.

### Can I build Glide myself?

Yes. Clone [the repository](https://github.com/d4mr/glide) and open it in Xcode. The license is MIT, so you can change it and share your version.

### Does KDE Connect work on a Mac?

Yes. It’s on the App Store for macOS 13 or later, and must be installed on both devices.
