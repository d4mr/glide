title: Use your iPhone as a Mac trackpad without Wi-Fi
h1: How to use your iPhone as a trackpad without a Wi-Fi network
description: No router? Use your iPhone’s hotspot, or let Glide connect the two devices directly. Both get around hotel and office networks that keep devices apart.
updated: 2026-12-25
order: 7

You don’t need a Wi-Fi network. With [Glide](/) you can join your iPhone’s hotspot from the Mac, or let the two devices connect directly to each other. Both work on a train, in a hotel or in a meeting room, and neither needs an internet connection.

## Option 1: your iPhone’s hotspot

This is the smoother one.

:::steps
hotspot | Turn on the hotspot | On the iPhone, open Settings, then Personal Hotspot, and turn on Allow Others to Join.
joinwifi | Join it from the Mac | Pick your iPhone in the Mac’s Wi-Fi menu.
pick | Tap your Mac | Open Glide on the phone. Your Mac is in the list.
:::

The pointer’s movements stay between the two devices and use none of your data. But the Mac is now online through your phone, and other apps on it may use a lot. Low Data Mode helps, in the Mac’s Wi-Fi settings for that network.

## Option 2: directly, with no network at all

:::steps
wifion | Leave Wi-Fi switched on | On both devices. They don’t have to be connected to anything.
clickglider | Click Glide in the menu bar | Phones nearby can find your Mac for the next minute.
pick | Tap your Mac | Open Glide on the iPhone. Your Mac appears within a few seconds.
:::

This uses Apple’s peer-to-peer Wi-Fi, the same kind of link that AirDrop uses. The pointer can feel less smooth than on a shared network, because the radio has to share its time. We [measured why](/engineering/awdl-wifi-latency).

## Hotel, office and guest networks

These often block devices from seeing each other, even when both are online. The usual sign is that the Mac never appears in the list although everything looks right.

You can’t fix that from your side, but both options above avoid it. The hotspot is the better choice if you’ll be there for a while.

## Questions

### Does Glide work over Bluetooth?

No, it uses Wi-Fi. Direct mode needs Wi-Fi switched on but no network.

### Does it need the internet?

No. Glide never sends your touches or typing over the internet. The Mac app only goes online to look for updates.

### Can I control my Mac from another city?

Not with Glide. It works on your local network or close by. For a Mac far away you need remote desktop software.
