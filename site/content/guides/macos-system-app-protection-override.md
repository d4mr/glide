title: System & App Protection Override on macOS 27: what it is
h1: What is System & App Protection Override on macOS 27?
description: It’s the macOS 27.3 name for the permission that lets an app control your Mac, called Accessibility until macOS 26. What it allows, and how to grant or remove it.
updated: 2026-12-25
order: 11

System & App Protection Override is the permission in macOS 27.3 that lets an app control your Mac: move the pointer, press keys and work with other apps’ windows. Until macOS 26 it was called Accessibility. You’ll find it in System Settings, under Privacy & Security.

If a trackpad, window manager or automation app connects but nothing happens, this is almost always why.

## It has had three names

| macOS | What it’s called |
| --- | --- |
| 26 and earlier | Accessibility |
| 27.0 to 27.2 | Device Control and Data Access |
| 27.3 and later | System & App Protection Override |

The history comes from [TidBITS](https://tidbits.com/2026/12/08/macos-27-3-makes-powerful-app-permissions-scarier-and-more-confusing/). In 27.3 there’s still a list called Accessibility, but it’s now for assistive tools. Many guides online, and one of Apple’s own older pages, still send you there.

## What it allows

[Apple’s explanation](https://support.apple.com/en-us/149699) is blunt: an app with the full permission can control your Mac, reach your data, see every window and read every key you press. So give it only to apps you trust, and only when you see why they need it.

Apple gives you two ways to answer:

- **Choose which apps** it may control, each either always or by asking first.
- **Override the protections** altogether. You confirm what this allows and type your password.

## Which to choose for a trackpad app

A trackpad has to work wherever you point it, including the Dock, the Finder and Mission Control. Choosing apps one by one would limit it to those apps, so for [Glide](/) pick **Override System Protections**. Some versions of the dialog say Bypass instead of Override.

Glide uses it to move the pointer, click, scroll and press the keys you type on your phone. It doesn’t read your screen or record keystrokes. You don’t have to take our word for that, because [the source is public](https://github.com/d4mr/glide).

## Take it away again

1. Open System Settings, then Privacy & Security.
2. Open System & App Protection Override. On older versions, open the name in the table above.
3. Select the app and click the minus button.

Do this for every app you no longer use. It’s worth a look once in a while.

## Questions

### Why does the list say Accessibility if it isn’t about accessibility?

The feature was built so screen readers and similar tools could work with other apps. Other kinds of app use the same abilities, so for years they asked for the same permission. macOS 27.3 separates the two.

### Did updating to macOS 27.3 remove my permissions?

It shouldn’t have. TidBITS reports that apps you’d already approved keep their access.

### I gave permission and the app still doesn’t work. What now?

Quit the app and open it again, because macOS can keep giving a running app the old answer. If that fails, remove it from the list with the minus button and approve it again.
