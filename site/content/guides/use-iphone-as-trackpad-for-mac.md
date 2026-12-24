title: How to use your iPhone as a trackpad for your Mac (free)
h1: How to use your iPhone as a trackpad for your Mac
description: Install Glide on your iPhone and your Mac, tap your Mac’s name and type a six-digit code. It’s free, works over Wi-Fi or without it, and needs no account.
updated: 2026-12-25
order: 1

Install a trackpad app on both devices, because [Apple has no built-in way to do this](/guides/does-apple-have-iphone-trackpad-for-mac). With [Glide](/), which is free and open source, you tap your Mac’s name on the phone, type a six-digit code once, and the phone’s screen becomes a multi-touch trackpad.

It takes about two minutes. You need macOS 14 or later and iOS 17 or later.

## Set it up

1. **On the Mac**, [download Glide](/download/mac), open the disk image and drag Glide to Applications. Open it. A small paper glider appears in the menu bar.
2. **Give it permission** when macOS asks. Glide moves the pointer and presses keys for you, and macOS only allows that with your say-so. On macOS 27 [choose Override System Protections](/guides/macos-system-app-protection-override).
3. **On the iPhone**, get Glide from the [App Store](https://apps.apple.com/app/id6850888997). Open it and allow Local Network access, so it can find your Mac.
4. **Tap your Mac** in the list and type the six-digit code from Glide’s menu on the Mac.

From then on it connects by itself when you open the app.

## What your fingers do

| On the iPhone | On the Mac |
| --- | --- |
| Slide one finger | Move the pointer |
| Tap | Click |
| Tap twice | Double-click |
| Tap with two fingers | Right-click |
| Slide two fingers | Scroll, with momentum |
| Tap, then slide straight away | Drag a window or select text |
| Swipe up with three fingers | Mission Control |
| Swipe down with three fingers | App Exposé |
| Swipe sideways with three fingers | Switch Spaces |

There are also Left and Right buttons at the bottom if you’d rather press something, a keyboard button at the top, and a [media remote](/guides/control-mac-from-couch) in the second tab.

## Make it feel right

Glide uses your Mac trackpad’s own acceleration curve and follows the Tracking speed in System Settings. If you want bigger movements from smaller strokes, click Glide in the menu bar and raise Pointer acceleration. Slow, careful movement stays the same.

If the pointer steps instead of gliding, that’s usually busy Wi-Fi. See [how to fix a stuttering pointer](/engineering/wifi-jitter-buffer-pointer).

## What it can’t do

- Pinch to zoom and Force Touch don’t work yet.
- It doesn’t show your Mac’s screen on the phone. For that you need a remote desktop app.
- It only works with Macs, not Windows PCs.
- It can’t type the password when a Mac has just started up, because Glide opens after you log in.

## Questions

### Is there a free app to use an iPhone as a trackpad for a Mac?

Yes. Glide is free, with no ads, subscription or in-app purchases, and its source code is public under the MIT license.

### Do I need to install something on the Mac?

Yes. Every app of this kind needs something on the Mac to receive your touches and move the pointer. Glide’s Mac app sits in the menu bar.

### Does it work over Bluetooth?

Glide uses Wi-Fi, not Bluetooth. If the two devices share no network, it can connect them directly over Wi-Fi.

### Can I use an iPhone with a cracked or old screen?

If it runs iOS 17 and still responds to touch, yes. An old iPhone in a drawer makes a good spare trackpad. The iPhone XS, XR and later can run iOS 17.

### Does it drain the battery?

The phone’s screen is on while you use it, so expect some battery use. Nothing is sent while your fingers are still.
