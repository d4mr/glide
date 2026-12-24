title: iPhone trackpad app can’t find your Mac? How to fix it
h1: Your iPhone can’t find your Mac: how to fix it
description: Work through six checks, most likely first: is Glide running, Local Network permission, the same network, guest Wi-Fi, VPNs and the Mac’s firewall.
updated: 2026-12-25
order: 8

Check three things first: Glide is running on the Mac, Local Network is on for Glide in the iPhone’s settings, and both devices are on the same Wi-Fi. If they are and the Mac still doesn’t appear, the network is probably keeping the devices apart. Your iPhone’s hotspot gets around that.

These steps are for [Glide](/), but most of them apply to any app that looks for a Mac on your network.

## Check these in order

:::checks
menubar | Is Glide open on the Mac? | Mac: look for the paper glider in the menu bar | It has no Dock icon. On a Mac with a notch and a crowded menu bar the icon can be hidden, so quit a few other menu-bar apps.
phone | Is Local Network allowed? | iPhone: Settings › Privacy & Security › Local Network | Turn on Glide. If you tapped Don’t Allow the first time, iOS won’t ask again.
wifi | Are both on the same network? | Both: compare the Wi-Fi names | Many homes have two names for one router, and some have a separate guest network. A Mac on a cable is fine if it’s plugged into the same router.
shield | Is a VPN running? | Both: pause it and look again | Some VPNs and work security tools block other devices on your network.
lock | Is the Mac’s firewall blocking it? | Mac: System Settings › Network › Firewall › Options | Glide should be set to allow incoming connections. Block all incoming connections should be off.
moon | Is the Mac awake? | Mac: wake it up | A sleeping Mac doesn’t answer.
:::

## If the network is the problem

Hotel, office, school and guest networks often stop devices from seeing each other. This is called client isolation. It’s set on the router, and no app setting changes it. You have two ways around it:

:::steps
joinwifi | Join your iPhone’s hotspot from the Mac | This is the more reliable one.
clickglider | Or connect directly | Leave Wi-Fi on for both and click Glide in the Mac’s menu bar. Your Mac appears on the phone within a few seconds. You need version 1.4 or later of both apps.
:::

There’s a full walkthrough in [using Glide without Wi-Fi](/guides/use-iphone-as-trackpad-without-wifi).

## If it finds the Mac but won’t connect

:::points
- | The code is wrong or old | Look at the code in Glide’s menu on the Mac and type it again. If someone made a new code, every phone needs the new one.
- | It connects but the pointer doesn’t move | The Mac hasn’t given Glide permission. Open Glide’s menu and follow the button to System Settings.
:::

## Questions

### Why does the app need Local Network access?

iOS asks for this whenever an app talks to other devices on your Wi-Fi. Without it, Glide can’t see your Mac at all.

### Does it matter if one device is on 2.4 GHz and the other on 5 GHz?

Usually not, if both belong to the same router. A few routers keep the two apart. If yours does, put both devices on the same one.

### Can I type in the Mac’s IP address instead?

No. Glide finds Macs by itself. On a network that blocks it from doing so, an address usually wouldn’t work either.
