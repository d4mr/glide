title: Fix a stuttering wireless pointer with a jitter buffer
h1: Why a wireless pointer stutters, and how a jitter buffer fixes it
description: Wi-Fi delivers packets in clumps, so a remote pointer steps instead of gliding. A small jitter buffer replays the motion evenly, for a few ms of delay.
updated: 2026-12-25
order: 7

A wireless pointer stutters because Wi-Fi delivers packets in clumps: three moves in one millisecond, then nothing for twenty. If you apply each one as it arrives, the pointer steps. A jitter buffer holds the movement back for a few milliseconds and replays it at the pace your finger drew it.

:::stutter
:::

Video calls do the same for sound. [Glide](/) has it as an option called Motion smoothing, and it’s off by default.

## Why it’s off by default

Smoothing costs delay. On good Wi-Fi, moving at once feels better than moving evenly a little later. Glide’s buffer waits at least 4 ms and at most 45 ms, depending on how uneven the network is. If your pointer already glides, leave it off.

## How it works

:::playout
:::

**1. Stamp every sample.** The phone sends the time it read the finger, not the time it sent the packet. Without that, the Mac can’t tell a slow finger from a slow network.

**2. Match the two clocks.** The phone’s clock and the Mac’s don’t agree, and they don’t have to. Take arrival time minus sample time for every packet in the last two seconds. The smallest result came from the fastest packet, so use it as the offset.

**3. Measure the lateness.** Compare the other packets with that fastest one. Glide takes the 95th percentile, adds the usual time between samples and one millisecond, and uses that as the wait.

:::wait
:::

**4. Grow fast, shrink slowly.** When the network gets worse, the wait should catch up at once. When it improves, ease off, or the pointer speeds up and slows down as you watch.

**5. Spread each move out.** A sample covers the time since the one before it, often 8 ms. Glide plays it back evenly over that time, in 4 ms ticks.

**6. Empty the buffer before a click.** Otherwise the click lands before the pointer gets there. This is the easiest step to forget and the most annoying to use without.

## When a packet is too late

Don’t play it in the past, and don’t drop it, because that distance would be lost for good. Start it now and squeeze it into half its usual time to catch up.

The code has no timers or system calls in it, so it’s easy to test: [MotionPlayout.swift](https://github.com/d4mr/glide/blob/main/GlideHost/MotionPlayout.swift).

## Fix the network first

A buffer hides uneven Wi-Fi. These remove it:

- Use the 5 GHz or 6 GHz band.
- Move closer to the router, or plug the Mac into Ethernet.
- Check whether [peer-to-peer Wi-Fi is on](/engineering/awdl-wifi-latency). It was the biggest cause we found.

## Questions

### How do I turn on smoothing in Glide?

Click Glide in the Mac’s menu bar and switch on Motion smoothing.

### Does smoothing make the pointer less accurate?

No. All the movement is still applied, just a little later. The pointer stops in the same place.
