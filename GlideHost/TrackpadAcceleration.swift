//
//  TrackpadAcceleration.swift
//  Glide (macOS host)
//
//  Pointer acceleration that matches the Mac's own trackpad exactly, rather
//  than a hand-tuned curve. macOS's trackpad driver publishes its
//  acceleration as a set of parametric curves in the I/O Registry
//  (`HIDAccelCurves`), one per position of the Trackpad speed slider. The
//  evaluation below is a transcription of Apple's open-source
//  IOHIDFamily (IOHIDAccelerationAlgorithm.cpp, IOHIDParametricAcceleration,
//  and IOHIDAcceleration.cpp, IOHIDPointerAccelerator), quirks included.
//
//  The phone's finger travel is converted into the trackpad's own units
//  (400 counts per inch, reports at 120 Hz), so with the speed multiplier
//  at 1 a centimetre on the phone moves the cursor exactly as far, at the
//  same speed, as a centimetre on the built-in trackpad.
//

import Foundation
import IOKit

/// One parametric curve, already blended for the current speed setting.
struct ParametricCurve {
    var gainLinear = 1.0, gainParabolic = 0.0, gainCubic = 0.0, gainQuartic = 0.0
    var tangentLinear = 0.0, tangentParabolicRoot = 0.0
    var index = 0.0

    private var tangent = [Double.greatestFiniteMagnitude, .greatestFiniteMagnitude]
    private var m = [0.0, 0.0], b = [0.0, 0.0]

    static let resolution = 400.0      // HIDPointerResolution, counts per inch
    static let frameRate = 67.0        // FRAME_RATE in IOHIDAcceleration.hpp
    static let cursorScale = 96.0 / 67.0

    init(_ dict: [String: Double]) {
        func v(_ k: String) -> Double { (dict["HIDAccel" + k] ?? 0) / 65536 }
        gainLinear = v("GainLinear"); gainParabolic = v("GainParabolic")
        gainCubic = v("GainCubic"); gainQuartic = v("GainQudratic")
        tangentLinear = v("TangentSpeedLinear"); tangentParabolicRoot = v("TangentSpeedParabolicRoot")
        index = v("Index")
    }

    /// IOHIDParametricAcceleration::CreateWithParameters: pick the curve for
    /// `acceleration`, interpolating between neighbours, then precompute
    /// the tangent segments.
    init?(curves: [ParametricCurve], acceleration: Double) {
        let sorted = curves.sorted { $0.index < $1.index }
        guard !sorted.isEmpty, acceleration >= 0 else { return nil }
        var i = 0
        for (k, c) in sorted.enumerated() where acceleration >= c.index { i = k }
        var c = sorted[i]
        if c.index < acceleration, i + 1 < sorted.count {
            let n = sorted[i + 1]
            let r = (acceleration - c.index) / (n.index - c.index)
            func lerp(_ a: Double, _ b: Double) -> Double { a + r * (b - a) }
            c.gainLinear = lerp(c.gainLinear, n.gainLinear)
            c.gainParabolic = lerp(c.gainParabolic, n.gainParabolic)
            c.gainCubic = lerp(c.gainCubic, n.gainCubic)
            c.gainQuartic = lerp(c.gainQuartic, n.gainQuartic)
            c.tangentLinear = lerp(c.tangentLinear, n.tangentLinear)
            c.tangentParabolicRoot = lerp(c.tangentParabolicRoot, n.tangentParabolicRoot)
            c.index = acceleration
        }
        self = c
        precompute()
    }

    private func f1(_ x: Double) -> Double {
        // Apple's code raises the product (gain × speed) to each power.
        gainLinear * x + pow(gainParabolic * x, 2) + pow(gainCubic * x, 3) + pow(gainQuartic * x, 4)
    }

    private func f1Slope(_ x: Double) -> Double {
        gainLinear + 2 * x * pow(gainParabolic, 2) + 3 * pow(x, 2) * pow(gainCubic, 3)
            + 4 * pow(x, 3) * pow(gainQuartic, 4)
    }

    private mutating func precompute() {
        if tangentLinear != 0 {
            let y0 = f1(tangentLinear)
            m[0] = f1Slope(tangentLinear)
            b[0] = y0 - m[0] * tangentLinear
            tangent[0] = tangentLinear
            if tangentParabolicRoot != 0 {
                let y1 = m[0] * tangentParabolicRoot + b[0]
                m[1] = 2 * y1 * m[0]
                b[1] = y1 * y1 - m[1] * tangentParabolicRoot
                tangent[1] = tangentParabolicRoot
            }
        } else if tangentParabolicRoot != 0 {
            let y0 = f1(tangentParabolicRoot)
            m[1] = f1Slope(tangentParabolicRoot)
            b[1] = y0 * y0 - m[1] * tangentParabolicRoot
            tangent[0] = tangentParabolicRoot
        }
    }

    /// IOHIDParametricAcceleration::multiplier. `value` is device speed in
    /// counts per report.
    func multiplier(_ value: Double) -> Double {
        let x = value / (Self.resolution / Self.frameRate)
        let y: Double
        if x <= tangent[0] {
            y = f1(x)
        } else if x <= tangent[1] && tangent[0] == tangentLinear {
            y = m[0] * x + b[0]
        } else {
            y = (m[1] * x + b[1]).squareRoot()
        }
        return y * Self.cursorScale
    }
}

/// Per-phone pointer acceleration using the Mac trackpad's curve.
final class PointerAcceleration {
    /// How much faster than measured the curve is told the finger moves.
    /// The phone's surface is about half the width of a MacBook trackpad,
    /// so strokes never reach trackpad speeds and big moves never kick in.
    /// Boosting only the speed the curve sees leaves slow, precise movement
    /// at exact trackpad parity (the curve is linear there) and brings the
    /// acceleration in sooner.
    var sensitivity: Double = 2.0

    /// UIKit points per physical inch on iPhone (153 on Pro Max, 163 on
    /// most others).
    static let phonePointsPerInch = 160.0
    /// The trackpad's report rate; Apple normalises speed to it.
    static let reportRate = 120.0

    private let curve: ParametricCurve

    init(curve: ParametricCurve) { self.curve = curve }

    // Velocity smoothing. The trackpad reports at 120 Hz from already
    // filtered hardware; the phone's samples come twice as often with
    // coarser timing, and the curve's cubic terms turn that noise into gain
    // spikes. Averaging the last couple of samples' speed calms it without
    // smoothing position. Reset at a pause or a reversal, so a new stroke
    // starts from its own speed.
    private var smoothedVelocity = 0.0
    private var lastDirection = (x: 0.0, y: 0.0)
    private var lastCall = -Double.infinity

    /// Gain for a phone-point delta made over `span` seconds of finger time.
    func gain(dx: Double, dy: Double, span: Double) -> Double {
        let countsPerPoint = ParametricCurve.resolution / Self.phonePointsPerInch
        let length = (dx * dx + dy * dy).squareRoot()
        let counts = length * countsPerPoint
        // Counts per 120 Hz report, whatever rate the phone sampled at.
        let raw = max(counts * (1 / Self.reportRate) / max(span, 0.002), 1.0 / 65536)

        let now = ProcessInfo.processInfo.systemUptime
        let direction = length > 0 ? (dx / length, dy / length) : lastDirection
        let reversed = direction.0 * lastDirection.x + direction.1 * lastDirection.y < 0
        if now - lastCall > 0.05 || reversed {
            smoothedVelocity = raw
        } else {
            smoothedVelocity += (raw - smoothedVelocity) * 0.5
        }
        lastCall = now
        lastDirection = (direction.0, direction.1)

        let velocity = max(smoothedVelocity, 1.0 / 65536)
        let seen = velocity * sensitivity
        return curve.multiplier(seen) / seen * countsPerPoint
    }
}

/// Reads the trackpad's curves and the user's Trackpad speed from the
/// I/O Registry, falling back to this MacBook's values (captured
/// 2026-12-17) on Macs without a trackpad.
enum TrackpadCurveSource {
    static func current() -> ParametricCurve {
        let (curves, setting) = fromRegistry(type: "HIDTrackpadAcceleration", curvesKey: "HIDAccelCurves")
            ?? (fallbackCurves, nil)
        let acceleration = setting ?? preferenceSetting() ?? 0.6875
        return ParametricCurve(curves: curves, acceleration: acceleration)
            ?? ParametricCurve(curves: fallbackCurves, acceleration: 0.6875)!
    }

    /// The trackpad's two-finger scroll curve (`HIDScrollAccelCurves`) at
    /// the user's Scrolling speed.
    static func scroll() -> ParametricCurve {
        let (curves, setting) = fromRegistry(type: "HIDTrackpadScrollAcceleration",
                                             curvesKey: "HIDScrollAccelCurves") ?? (fallbackScrollCurves, nil)
        return ParametricCurve(curves: curves, acceleration: setting ?? 0.3125)
            ?? ParametricCurve(curves: fallbackScrollCurves, acceleration: 0.3125)!
    }

    private static func fromRegistry(type: String, curvesKey: String) -> ([ParametricCurve], Double?)? {
        let typeKey = type == "HIDTrackpadAcceleration" ? "HIDPointerAccelerationType" : "HIDScrollAccelerationType"
        var iterator: io_iterator_t = 0
        guard IOServiceGetMatchingServices(kIOMainPortDefault, IOServiceMatching("IOHIDEventService"),
                                           &iterator) == KERN_SUCCESS else { return nil }
        defer { IOObjectRelease(iterator) }
        while case let service = IOIteratorNext(iterator), service != 0 {
            defer { IOObjectRelease(service) }
            func prop(_ key: String) -> Any? {
                IORegistryEntryCreateCFProperty(service, key as CFString, kCFAllocatorDefault, 0)?
                    .takeRetainedValue()
            }
            guard prop(typeKey) as? String == type,
                  let raw = prop(curvesKey) as? [[String: NSNumber]], !raw.isEmpty else { continue }
            let curves = raw.map { ParametricCurve($0.mapValues(\.doubleValue)) }
            var setting: Double?
            if let props = prop("HIDEventServiceProperties") as? [String: Any],
               let v = props[type] as? NSNumber {
                setting = v.doubleValue / 65536
            }
            return (curves, setting)
        }
        return nil
    }

    private static func preferenceSetting() -> Double? {
        CFPreferencesCopyValue("com.apple.trackpad.scaling" as CFString, kCFPreferencesAnyApplication,
                               kCFPreferencesCurrentUser, kCFPreferencesAnyHost) as? Double
    }

    private static let fallbackCurves: [ParametricCurve] = [
        [0, 65536, 0, 0, 484966, 1376256], [8192, 64881, 32768, 5243, 478413, 1310720],
        [32768, 64225, 43254, 6554, 471859, 1245184], [45056, 62915, 54395, 7864, 465306, 1179648],
        [57344, 61604, 65536, 9830, 458752, 1114112], [65536, 60293, 75366, 11796, 458752, 1048576],
        [98304, 58327, 85197, 13763, 458752, 983040], [131072, 56361, 95027, 15729, 458752, 917504],
        [163840, 54395, 108790, 18350, 458752, 851968], [196608, 65536, 123208, 23593, 458752, 786432],
    ].map { v in
        ParametricCurve(["HIDAccelIndex": v[0], "HIDAccelGainLinear": v[1], "HIDAccelGainParabolic": v[2],
                         "HIDAccelGainCubic": v[3], "HIDAccelTangentSpeedLinear": v[4],
                         "HIDAccelTangentSpeedParabolicRoot": v[5]])
    }

    private static let fallbackScrollCurves: [ParametricCurve] = [
        [0, 65536, 0, 393216, 786432], [8192, 62259, 39322, 406323, 786432],
        [32768, 58982, 58982, 419430, 786432], [45056, 55706, 78643, 432538, 786432],
        [57344, 52429, 91750, 445645, 786432], [65536, 49152, 104858, 458752, 786432],
        [98304, 45875, 117965, 471859, 786432], [131072, 42598, 131072, 484966, 786432],
        [163840, 39322, 144179, 498074, 786432], [196608, 36045, 157286, 511181, 786432],
    ].map { v in
        ParametricCurve(["HIDAccelIndex": v[0], "HIDAccelGainLinear": v[1], "HIDAccelGainParabolic": v[2],
                         "HIDAccelTangentSpeedLinear": v[3], "HIDAccelTangentSpeedParabolicRoot": v[4]])
    }
}
