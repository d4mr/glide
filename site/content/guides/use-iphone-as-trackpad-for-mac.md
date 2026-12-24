title: How to use your iPhone as a trackpad for your Mac (free)
h1: How to use your iPhone as a trackpad for your Mac
description: Install Glide on your iPhone and your Mac, tap your Mac’s name and type a six-digit code. It’s free, works over Wi-Fi or without it, and needs no account.
updated: 2026-12-25
order: 1

Install a trackpad app on both devices, because [Apple has no built-in way to do this](/guides/does-apple-have-iphone-trackpad-for-mac). With [Glide](/), which is free and open source, you tap your Mac’s name on the phone, type a six-digit code once, and the phone’s screen becomes a multi-touch trackpad.

It takes about two minutes. You need macOS 14 or later and iOS 17 or later.

## Set it up

:::steps
dmg | Put Glide on the Mac | [Download it](/download/mac), open the disk image and drag Glide to Applications. Open it. A paper glider appears in the menu bar.
permit | Give it permission | Glide moves the pointer and presses keys, so macOS asks you first. On macOS 27 [choose Override System Protections](/guides/macos-system-app-protection-override).
appstore | Get it on the iPhone | It’s on the [App Store](https://apps.apple.com/app/id6850888997), free.
localnet | Allow Local Network | The iPhone asks when you open Glide. This is how it finds your Mac.
pick | Tap your Mac | It’s in the list under Nearby Macs.
code | Type the six-digit code | It’s in Glide’s menu on the Mac. You do this once.
:::

From then on it connects by itself when you open the app.

## What your fingers do

:::fingers
slide | Slide one finger | Move the pointer
tap | Tap | Click
twice | Tap twice | Double-click
two-tap | Tap with two fingers | Right-click
two-slide | Slide two fingers | Scroll, with momentum
drag | Tap, then slide straight away | Drag a window or select text
three-up | Swipe up with three | Mission Control
three-down | Swipe down with three | App Exposé
three-side | Swipe sideways with three | Switch Spaces
:::

See them move in the [full list of gestures](/guides/trackpad-gestures-on-iphone).

## What else is on the screen

:::crops
top | Keyboard, top right | Type on the Mac, [shortcuts included](/guides/use-iphone-as-keyboard-for-mac).
tabs | Remote, in the second tab | Play, pause, skip and volume. Good [from the couch](/guides/control-mac-from-couch).
buttons | Left and Right, at the bottom | If you’d rather press something than tap.
:::

## Make it feel right

Glide uses your Mac trackpad’s own acceleration curve and follows the Tracking speed in System Settings.

:::points
- | Want bigger movements? | Click Glide in the menu bar and raise Pointer acceleration. Slow, careful movement stays close to what it was.
- | Pointer steps instead of gliding? | That’s usually busy Wi-Fi. See [how to fix a stuttering pointer](/engineering/wifi-jitter-buffer-pointer).
:::

## What it can’t do

:::limits
Pinch to zoom and Force Touch | They don’t work yet.
Show your Mac’s screen | For that you need a remote desktop app.
Control a Windows PC | It only works with Macs.
Type the password at start-up | Glide opens after you log in.
:::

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
