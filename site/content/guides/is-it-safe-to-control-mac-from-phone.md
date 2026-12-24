title: Is it safe to control your Mac from your phone?
h1: Is it safe to control your Mac from your phone?
description: What a phone trackpad app can do to your Mac, six things to check before you trust one, and how Glide answers each, including what it doesn’t protect against.
updated: 2026-12-25
order: 12

It can be, if the connection is encrypted, needs a code, and stays on your own network. An app like this can click and type anything on your Mac, so check those three things, and who made it, before you give it permission.

We make [Glide](/), so below we answer each question for our own app, weak points included.

## Six things to check, and Glide’s answers

:::answers
Is the connection encrypted? | Yes. | TLS for clicks and keys, DTLS for movement.
Can a stranger on my Wi-Fi connect? | Not without the code. | It’s six digits, in your Mac’s menu. After five wrong ones, they have to wait.
Does anything go through a server? | No. | The phone talks straight to the Mac.
Does it need an account? | No. | There’s nothing to sign up for.
Can I read the code? | Yes. | [All of it](https://github.com/d4mr/glide) is public.
Is the Mac app signed? | Yes. | Signed and notarized by Apple.
:::

Be wary of an app that connects with no code or password at all. Anyone on the same network could type on your Mac.

## What Glide doesn’t protect against

:::limits
Someone who sees your code | It stays the same until you change it. If you showed it to a room, click the arrow beside it in Glide’s menu to make a new one. That disconnects every phone.
A network full of strangers | Six digits is short. It suits a home network, not a conference. On a public network, use your iPhone’s hotspot or quit Glide when you’re done.
Someone holding your unlocked phone | If your phone is paired and unlocked, whoever has it can control your Mac when it’s nearby.
:::

## What the permission lets an app do

To move the pointer, a Mac app needs your permission in System Settings, under Privacy & Security. macOS has you turn it on yourself because it’s powerful. The app can press any key and click any button, and [Apple warns](https://support.apple.com/en-us/149699) that the full permission also lets an app see your windows and what you type. We explain it in [what the macOS 27 permission means](/guides/macos-system-app-protection-override).

A trackpad app can’t work without it. So what matters is whether you trust the maker, and who can send the app instructions.

## What Glide can see

:::points
- | Not your screen or your typing | It never looks at your screen or records what you type on the Mac.
- | What the phone knows | The Mac’s name, a few settings, and the title of what’s playing if you open the Remote tab.
- | No analytics | We collect none. The [privacy policy](/privacy) is short, because there’s little to say.
:::

## Questions

### Can someone hack my Mac through a trackpad app?

If an app accepts connections without a code or encryption, someone on your network could use it to type commands. Choose an app with both, and quit it on networks you don’t trust.

### Does Glide record what I type?

No. Keys go from the phone to the Mac and are pressed there. Nothing is saved or sent anywhere else.

### How do I remove access?

Quit Glide on the Mac and it stops listening. To remove it for good, delete it from Applications and take it off the list in System Settings, under Privacy & Security.
