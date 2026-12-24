title: Mac mini without a keyboard or mouse: what works and what doesn’t
h1: Using a Mac mini without a keyboard or mouse
description: You need a keyboard and mouse once, for the first set-up. After that a phone can do the daily work, apart from the password after a restart. How to set it up.
updated: 2026-12-25
order: 10

You need a real keyboard, and a mouse or trackpad, for the first set-up. After that you can put them in a drawer and use an iPhone as the trackpad and keyboard. The one catch is a restart: if FileVault is on, the Mac wants its password before any app can run.

## What you need, and when

| Moment | Can an iPhone do it? |
| --- | --- |
| First set-up of a new Mac | No. [Apple says to connect](https://support.apple.com/guide/mac-mini/set-up-your-mac-apd5bdcf1655/mac) a display, a keyboard, and a mouse or trackpad |
| Everyday use | Yes, with an app such as [Glide](/) |
| Typing your password after a restart | No, not with FileVault on |
| Waking a sleeping Mac | No, not with Glide |
| Installing an update that restarts the Mac | It can start it, but you may need the password afterwards |

Newer Macs offer to [set up with an iPhone or iPad](https://support.apple.com/en-us/122216). That copies your account and settings across. It doesn’t turn the phone into a mouse.

You can borrow the keyboard and mouse. Any USB pair will do.

## Set it up so you rarely need them again

While the keyboard and mouse are still connected:

1. [Download Glide](/download/mac), move it to Applications, open it and give it permission.
2. In Glide’s menu, turn on **Open at login**.
3. Pair your iPhone with the six-digit code, and check that it connects.
4. In System Settings, under Energy, stop the Mac from sleeping by itself when the display is off.
5. Turn on **Screen Sharing** in System Settings, under General, then Sharing. If something goes wrong, another Mac can take over.

## The restart problem

FileVault encrypts the disk, and the login password unlocks it. Until then, macOS hasn’t started your account, so Glide isn’t running. You have three choices:

- **Keep a cheap USB keyboard nearby.** It’s the simplest answer and the one we’d pick.
- **Unlock over the network.** On Apple silicon with macOS 26 or later, a Mac with Remote Login on [can be unlocked over SSH](https://support.apple.com/guide/security/managing-filevault-sec8447f5049/web) after a restart. You need another computer, or an SSH app on the phone.
- **Turn off FileVault and turn on automatic login.** Then Glide starts without help. But anyone who picks up the Mac can turn it on and see everything, so do this only for a Mac with nothing private on it.

## If it’s connected to a TV

This is where a phone is better than a mouse, because there’s often no desk. See [controlling your Mac from the couch](/guides/control-mac-from-couch) for the media remote and the shortcuts that help.

## Questions

### Can I set up a new Mac mini with only my iPhone?

No. Apple’s instructions call for a keyboard and a mouse or trackpad. The iPhone can copy your settings across during set-up, but it can’t replace them.

### Do I need Apple’s keyboard and mouse?

No. Any USB keyboard and mouse work for set-up.

### Can I run a Mac mini with no display either?

Yes, after set-up. Apple describes running it as a server and managing it with Screen Sharing or Remote Login. Glide isn’t the tool for that, because it doesn’t show you the Mac’s screen.
