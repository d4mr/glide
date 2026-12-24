title: The Mac trackpad’s acceleration curve, with real numbers
h1: How macOS trackpad acceleration works, with the actual curve
description: macOS stores trackpad acceleration as ten parametric curves you can read with one command. Here are the formula, the values from a MacBook Pro, and Swift to evaluate it.
updated: 2026-12-25
order: 1

macOS turns finger speed into pointer speed with a set of parametric curves that the trackpad’s driver publishes in the I/O Registry, one for each step of the Tracking speed slider. At the default setting, a slow finger moves the pointer about 4 points per millimetre and a fast flick moves it more than 25.

We needed this for [Glide](/), which makes an iPhone feel like a Mac trackpad. Guessing a curve felt wrong within seconds, so we read the real one.

## Read the curve from your own Mac

```bash
ioreg -l -w0 | grep '"HIDAccelCurves"'
```

On a MacBook Pro (Mac16,5) running macOS 27.3 this prints ten entries. Every value is 16.16 fixed point, so divide by 65,536. This is the default one, index 0.6875:

| Key | Raw | Value |
| --- | --- | --- |
| `HIDAccelIndex` | 45056 | 0.6875 |
| `HIDAccelGainLinear` | 62915 | 0.960 |
| `HIDAccelGainParabolic` | 54395 | 0.830 |
| `HIDAccelGainCubic` | 7864 | 0.120 |
| `HIDAccelTangentSpeedLinear` | 465306 | 7.10 |
| `HIDAccelTangentSpeedParabolicRoot` | 1179648 | 18.0 |

Your current setting is stored beside them as `HIDTrackpadAcceleration`. It’s 45056 at the default. If a setting falls between two curves, macOS blends their values.

## The formula

Apple’s evaluation code is open source, in `IOHIDAccelerationAlgorithm.cpp` in [IOHIDFamily](https://github.com/apple-oss-distributions/IOHIDFamily). For a speed `x`, the curve has three pieces:

1. **Below the first tangent speed**, a polynomial: `linear·x + (parabolic·x)² + (cubic·x)³ + (quartic·x)⁴`. Note that the gain is inside the power.
2. **Between the two tangent speeds**, a straight line that continues the polynomial’s slope.
3. **Above the second**, a square root, so very fast flicks stop getting faster in proportion.

`x` is not millimetres per second. It’s the number of trackpad counts in a report, divided by 400/67. The trackpad has 400 counts per inch and we treat it as reporting 120 times a second. The result is multiplied by 96/67.

## What that means for your finger

We evaluated the curve at several finger speeds. Each cell is how many points the pointer travels per millimetre of finger travel.

| Finger speed | Slowest setting | Default (0.6875) | Index 1.0 | Index 3.0 |
| --- | --- | --- | --- | --- |
| 10 mm/s | 3.8 | 4.2 | 4.6 | 6.7 |
| 25 mm/s | 3.8 | 5.1 | 6.2 | 11.2 |
| 50 mm/s | 3.8 | 6.5 | 9.0 | 18.7 |
| 100 mm/s | 3.8 | 9.4 | 14.6 | 34.0 |
| 200 mm/s | 3.8 | 15.2 | 25.9 | 65.9 |
| 400 mm/s | 3.8 | 26.1 | 47.1 | 128.5 |
| 600 mm/s | 3.8 | 31.3 | 57.0 | 156.7 |

Three things stand out:

- **The slowest setting has no acceleration** at these speeds. It’s a constant 3.8 points per millimetre.
- **Slow movement hardly changes with the setting.** At 10 mm/s, going from the slowest setting to the default adds about 10%.
- **The default curve bends at about 320 mm/s and again at about 820 mm/s.** Most everyday strokes stay in the first, polynomial piece.

These are calculated from the published curve, not measured with a camera. Other Macs can publish different values, so read your own.

## Evaluate it in Swift

```swift
struct Curve {
    let linear, parabolic, cubic, tangentLinear, tangentRoot: Double

    func points(perReport counts: Double) -> Double {
        let x = counts / (400.0 / 67.0)
        func f(_ x: Double) -> Double { linear * x + pow(parabolic * x, 2) + pow(cubic * x, 3) }
        let slope = linear + 2 * tangentLinear * pow(parabolic, 2) + 3 * pow(tangentLinear, 2) * pow(cubic, 3)
        let offset = f(tangentLinear) - slope * tangentLinear
        let y: Double
        if x <= tangentLinear {
            y = f(x)
        } else if x <= tangentRoot {
            y = slope * x + offset
        } else {
            let edge = slope * tangentRoot + offset
            let m = 2 * edge * slope
            y = (m * x + edge * edge - m * tangentRoot).squareRoot()
        }
        return y * 96.0 / 67.0
    }
}
```

This leaves out the quartic term, which is zero in every trackpad curve we read. The full version, with blending and the special cases, is [TrackpadAcceleration.swift](https://github.com/d4mr/glide/blob/main/GlideHost/TrackpadAcceleration.swift) in Glide, under the MIT license.

## Why a phone needs one change

A phone is about half as wide as a MacBook trackpad, so strokes are shorter and slower and rarely reach the steep part of the curve. Glide tells the curve that the finger is moving twice as fast as it is, without touching the distance. Slow, careful movement stays the same as on the Mac’s trackpad, and acceleration arrives sooner. You can change the factor from 1 to 4 in the Mac app.

One more detail matters. The cubic term turns noisy timing into jumps in speed, so Glide averages the last few speed samples. It never smooths the position, which would feel like lag.

## Questions

### Does macOS have trackpad acceleration?

Yes. On every setting above the slowest, moving your finger faster moves the pointer further for the same distance.

### What is the default trackpad speed value on a Mac?

On the MacBook Pro we checked, the default is 0.6875, stored in the I/O Registry as 45056 in 16.16 fixed point.

### Is the scroll curve the same?

No. Scrolling has its own set, `HIDScrollAccelCurves`, with its own speed setting. Glide uses that one for two-finger scrolling.
