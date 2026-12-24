title: Post trackpad-style scroll events on macOS (Swift, CGEvent)
h1: How to post trackpad-style scroll events on macOS with CGEvent
description: Set the scroll phase and momentum phase on a CGEvent and macOS treats it like a real trackpad, rubber-banding included. Working Swift and the values to use.
updated: 2026-12-25
order: 4

Create a scroll event in pixels, mark it as continuous, and set the scroll phase and momentum phase fields. Without the phases, macOS treats the event like a mouse wheel: no rubber-banding at the edges and no swiping between pages.

This is what [Glide](/) does to make two fingers on an iPhone scroll a Mac like its own trackpad.

## The code

```swift
import CoreGraphics

func postScroll(x: Int32, y: Int32, phase: Int64, momentum: Int64) {
    let event = CGEvent(scrollWheelEvent2Source: nil, units: .pixel,
                        wheelCount: 2, wheel1: y, wheel2: x, wheel3: 0)
    event?.setIntegerValueField(.scrollWheelEventIsContinuous, value: 1)
    event?.setIntegerValueField(.scrollWheelEventScrollPhase, value: phase)
    event?.setIntegerValueField(.scrollWheelEventMomentumPhase, value: momentum)
    event?.post(tap: .cghidEventTap)
}
```

`wheel1` is vertical and `wheel2` is horizontal. Your app needs permission to post events: call `CGRequestPostEventAccess()` to ask, and `CGPreflightPostEventAccess()` to check.

## The sequence macOS expects

| Moment | Scroll phase | Momentum phase |
| --- | --- | --- |
| Fingers start to scroll | 1 (began) | 0 |
| Fingers keep moving | 2 (changed) | 0 |
| Fingers lift | 4 (ended) | 0 |
| Coasting starts | 0 | 1 (began) |
| Coasting continues | 0 | 2 (continue) |
| Coasting ends | 0 | 3 (ended) |

Always finish what you start. A gesture that never ends leaves apps waiting, so Glide ends one by itself if nothing arrives for 0.15 seconds.

## Coasting is your job

macOS doesn’t add momentum to posted events. You have to keep sending smaller and smaller scrolls after the fingers lift. Glide does it 120 times a second:

1. Keep a running estimate of scroll speed while the fingers move, weighted towards the newest sample (65% new, 35% old).
2. When they lift, coast only if the speed is at least 160 pixels a second and the last movement was less than 70 ms ago. Otherwise a careful stop turns into a slide.
3. Each tick, multiply the speed by `exp(-4.6 × dt)` and post the distance.
4. Stop below 10 pixels a second.
5. If a finger touches the glass again, end the momentum at once. People expect to be able to catch a moving page.

We chose those numbers by feel, next to a real trackpad. They’re a good place to start, not Apple’s own values.

## Two traps

- **Don’t throw away fractions.** The event takes whole pixels. Keep the remainder and add it to the next event, or slow scrolling won’t move at all.
- **Send the first event even if it rounds to zero.** Otherwise the gesture never begins, and the next event arrives as “changed” with nothing before it.

## Questions

### Why don’t my posted scroll events rubber-band?

The scroll phase is probably missing. Set `scrollWheelEventIsContinuous` to 1 and send began, changed and ended in order.

### Can I post a pinch or a three-finger swipe with CGEvent?

There’s no public CGEvent type for them. Glide turns three-finger swipes into the keyboard shortcuts for Mission Control, App Exposé and Spaces. It doesn’t have pinch to zoom yet.

### Does this work in a sandboxed app?

Posting events worked inside the App Sandbox when we checked on macOS 27.3, once the person had granted permission.
