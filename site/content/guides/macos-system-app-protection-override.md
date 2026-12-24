title: System & App Protection Override on macOS 27: what it is
h1: What is System & App Protection Override on macOS 27?
description: It’s the macOS 27.3 name for the permission that lets an app control your Mac, called Accessibility until macOS 26. What it allows, and how to grant or remove it.
updated: 2026-12-25
order: 11

System & App Protection Override is the permission in macOS 27.3 that lets an app control your Mac: move the pointer, press keys and work with other apps’ windows. Until macOS 26 it was called Accessibility. You’ll find it in System Settings, under Privacy & Security.

If a trackpad, window manager or automation app connects but nothing happens, this is almost always why.

## One permission, three names

:::names
macOS 26 and earlier | Accessibility
macOS 27.0 to 27.2 | Device Control and Data Access
macOS 27.3 and later | System & App Protection Override
:::

The history comes from [TidBITS](https://tidbits.com/2026/12/08/macos-27-3-makes-powerful-app-permissions-scarier-and-more-confusing/). In 27.3 there’s still a list called Accessibility, but it’s now for assistive tools. Many guides online, and one of Apple’s own older pages, still send you there.

## What it allows

[Apple’s explanation](https://support.apple.com/en-us/149699) is blunt. An app with the full permission can:

:::limits
Control your Mac
Reach your data
See every window
Read every key you press
:::

So give it only to apps you trust, and only when you see why they need it.

## Which answer to pick

:::dialog
Choose Apps | It may control only those, each either always or by asking first. A trackpad would stop working everywhere else.
Override System Protections | It can work everywhere. You confirm what this allows and type your password. | For Glide, pick this one
:::

A trackpad has to work wherever you point it, including the Dock, the Finder and Mission Control. So for [Glide](/) pick **Override System Protections**. Apple’s help page says Bypass where macOS 27.3 itself says Override; they are the same choice.

Glide uses it to move the pointer, click, scroll and press the keys you type on your phone. It doesn’t read your screen or record keystrokes. You don’t have to take our word for that, because [the source is public](https://github.com/d4mr/glide).

## Take it away again

:::steps
privacy | Open Privacy & Security | It’s in System Settings.
plist | Open the permission | System & App Protection Override. On older versions, look for the older name.
minus | Select the app, click minus | Do this for every app you no longer use.
:::

## Questions

### Why does the list say Accessibility if it isn’t about accessibility?

The feature was built so screen readers and similar tools could work with other apps. Other kinds of app use the same abilities, so for years they asked for the same permission. macOS 27.3 separates the two.

### Did updating to macOS 27.3 remove my permissions?

It shouldn’t have. TidBITS reports that apps you’d already approved keep their access.

### I gave permission and the app still doesn’t work. What now?

Quit the app and open it again, because macOS can keep giving a running app the old answer. If that fails, remove it from the list with the minus button and approve it again.
