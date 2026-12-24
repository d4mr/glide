title: AWDL and Wi-Fi latency: why peer-to-peer made our app stutter
h1: Why turning on AWDL makes Wi-Fi stutter, and what to do instead
description: Setting includePeerToPeer on an idle listener took our packet lateness from about 3 ms to 50–100 ms. Here’s why, and how to use peer-to-peer Wi-Fi only when you need it.
updated: 2026-12-25
order: 2

Apple’s peer-to-peer Wi-Fi (AWDL) shares one radio with your normal network by hopping between channels. In our tests, just having a listener with `includePeerToPeer` switched on moved the 95th percentile of packet lateness from about 3 ms to 50–100 ms, even when nothing was using it.

For a file transfer that doesn’t matter. For a pointer that should follow your finger, it’s the difference between smooth and broken.

## What AWDL is

AWDL, short for Apple Wireless Direct Link, lets Apple devices talk to each other over Wi-Fi without a router. AirDrop is the best-known use. In the Network framework you opt in with one line:

```swift
parameters.includePeerToPeer = true
```

It’s tempting to leave that on everywhere, because then your app works with or without a shared network.

## What we saw

[Glide](/) sends pointer movement from an iPhone to a Mac over UDP, and stamps each sample with the time the finger was read. That lets the Mac measure how late each packet is compared with the fastest one in the last two seconds.

| Setup | 95th percentile lateness |
| --- | --- |
| Both devices on the same Wi-Fi, peer-to-peer off | about 3 ms |
| Same network, a peer-to-peer listener open and idle | 50–100 ms |

These are from our own devices and network, not a lab. Your numbers will differ, but the pattern was easy to repeat: the packets arrive in clumps, with gaps while the radio is on the other channel.

## Use the shared network first

What worked for us was to treat peer-to-peer as a fallback and to advertise it as a separate service.

1. **Always listen on the ordinary network**, with `includePeerToPeer` off.
2. **Open a second listener with a different Bonjour type** only when it’s needed. Glide opens it when the Mac isn’t on Wi-Fi itself, or for a minute after someone opens Glide’s menu with no phone connected.
3. **On the phone, look for the ordinary service first.** Glide starts looking for the direct one after two seconds without a connection.
4. **Close the peer-to-peer listener** as soon as a phone connects the normal way.

A personal hotspot counts as an ordinary network. It needs none of this.

The code is in [TouchpadServer.swift](https://github.com/d4mr/glide/blob/main/GlideHost/TouchpadServer.swift), in `updateNearby`.

## Two smaller things that help

- **Ask for the voice queue.** Setting `parameters.serviceClass = .interactiveVoice` marks packets for the Wi-Fi class with the lowest latency.
- **Don’t let the Mac doze.** A menu-bar app without windows can be slowed by App Nap. Glide holds a `.latencyCritical` activity while a phone is connected.

## Check your own network

While you move the pointer with Glide, the Mac app logs lateness every two seconds:

```bash
log stream --level info --predicate 'subsystem == "com.d4mr.glide.mac"'
```

Look at the `p95` value. If it’s a few milliseconds, your Wi-Fi is fine. If it’s tens of milliseconds, try 5 GHz, move closer to the router, or turn on Motion smoothing in Glide’s menu.

## Questions

### Does AWDL slow down Wi-Fi?

It can add delay, because one radio has to switch between your network’s channel and the peer-to-peer one. In our tests the effect on latency was large even with no peer-to-peer traffic.

### Should I set includePeerToPeer to true?

Only while you need it. If your app cares about latency, connect over the shared network first and turn peer-to-peer on when there isn’t one.

### Does Glide use AWDL?

Only when the iPhone and Mac share no network. It can feel less smooth that way than over shared Wi-Fi or a hotspot.
