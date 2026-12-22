//
//  TouchField.swift
//  Glide (iOS remote)
//
//  State and geometry for the reactive dot-matrix trackpad surface: maps
//  multi-touch contacts into physical millimeters, assigns per-finger hues,
//  tracks velocity for drag wakes, and spawns expanding ripples on tap.
//

import Foundation
import simd

// MARK: - GPU buffer layouts (must match TouchField.msl byte-for-byte)

struct FieldDot: Sendable {
    var rest: SIMD2<Float>
    var offset: SIMD2<Float> = .zero
    var velocity: SIMD2<Float> = .zero
    var _pad: SIMD2<Float> = .zero
    var heat: SIMD4<Float> = .zero
}

struct FieldFingerState: Sendable {
    var color: SIMD4<Float> = .zero
    var position: SIMD2<Float> = .zero
    var velocity: SIMD2<Float> = .zero
    var size: Float = 0
    var isTouching: UInt32 = 0
    var _pad0: UInt32 = 0
    var _pad1: UInt32 = 0
}

struct FieldRippleState: Sendable {
    var color: SIMD4<Float> = .zero
    var center: SIMD2<Float> = .zero
    var radius: Float = 0
    var amplitude: Float = 0
}

struct FieldUniforms: Sendable {
    var viewportSize: SIMD2<Float>
    var pixelsPerPoint: Float
    var pointsPerMillimeter: Float
    var deltaTime: Float
    var riseRate: Float
    var fallRate: Float
    var substeps: UInt32
    var fingerCount: UInt32
    var rippleCount: UInt32
    var reduceMotion: UInt32
    var dotCount: UInt32
}

// MARK: - Geometry

struct FieldGeometry: Sendable, Equatable {
    static let dotSpacing: Float = 2.6
    static let defaultCornerInset: Float = 0.75

    /// Physical surface dimensions in millimeters.
    let size: SIMD2<Float>
    /// Corner radius in millimeters matching the glass panel clip.
    let cornerRadius: Float

    init(size: SIMD2<Float>, cornerRadius: Float? = nil) {
        self.size = size
        self.cornerRadius = cornerRadius ?? (min(size.x, size.y) * 0.065)
    }

    func restPositions(inset: Float = Self.defaultCornerInset) -> [SIMD2<Float>] {
        let columns = Int(size.x / Self.dotSpacing)
        let rows = Int(size.y / Self.dotSpacing)
        guard columns > 0, rows > 0 else { return [] }
        let step = size / SIMD2(Float(columns), Float(rows))

        return (0..<rows).flatMap { row in
            (0..<columns).map { column in
                (SIMD2(Float(column), Float(row)) + 0.5) * step
            }
        }
        .filter { contains($0, inset: inset) }
    }

    func contains(_ point: SIMD2<Float>, inset: Float = 0) -> Bool {
        let radius = min(cornerRadius, min(size.x, size.y) * 0.5)
        let nearest = simd_clamp(point, SIMD2(repeating: radius), size - radius)
        return simd_distance(point, nearest) <= max(radius - inset, 0)
    }
}

// MARK: - Ripples

struct FieldRipple: Sendable {
    let center: SIMD2<Float>
    let color: SIMD3<Float>
    let birth: TimeInterval
    let strength: Float

    var lifetime: TimeInterval { 0.45 + 0.5 * Double(strength) }
    var reach: Float { 12 + 68 * strength }

    func isAlive(at time: TimeInterval) -> Bool {
        time - birth <= lifetime
    }

    func radius(at time: TimeInterval) -> Float {
        let remaining = max(0, 1 - progress(at: time))
        return 2 + (reach - 2) * (1 - remaining * remaining)
    }

    func amplitude(at time: TimeInterval) -> Float {
        let remaining = max(0, 1 - progress(at: time))
        return (0.35 + 0.65 * strength) * remaining * remaining
    }

    private func progress(at time: TimeInterval) -> Float {
        Float(max(0, time - birth) / lifetime)
    }
}

// MARK: - Contacts & touch field

struct FieldContact: Sendable {
    let identifier: Int
    /// Position in physical millimeters from the top-left of the surface.
    let position: SIMD2<Float>
    /// Normalized contact size (~0.35 for a light tip, ~1.0 normal, ~2.0 flat thumb).
    let size: Float
    let isTouching: Bool

    init(identifier: Int, position: SIMD2<Float>, size: Float = 1.0, isTouching: Bool = true) {
        self.identifier = identifier
        self.position = position
        self.size = size
        self.isTouching = isTouching
    }
}

final class TouchField {
    struct Finger {
        let slot: Int
        var position: SIMD2<Float>
        var velocity: SIMD2<Float> = .zero
        var size: Float
        var isTouching: Bool
        var lastSeen: TimeInterval
        var touchBegan: TimeInterval
        var touchOrigin: SIMD2<Float>
        var travel: Float = 0
        var peakSize: Float
    }

    static let tapMaximumDuration: TimeInterval = 0.28
    static let tapMaximumTravel: Float = 2.5
    static let settleDuration: TimeInterval = 3.5
    static let maximumFingers = 16
    static let maximumRipples = 16

    /// Per-finger luminous palette: slot 0 aligns with Glide's cyan-blue accent,
    /// followed by rose-pink, amber-gold, mint, and violet for multi-finger gestures.
    static let palette: [SIMD3<Float>] = [
        SIMD3(0.36, 0.72, 1.00),
        SIMD3(1.00, 0.44, 0.74),
        SIMD3(1.00, 0.74, 0.34),
        SIMD3(0.44, 0.94, 0.66),
        SIMD3(0.70, 0.56, 1.00),
        SIMD3(1.00, 0.54, 0.44),
        SIMD3(0.48, 0.92, 0.95),
        SIMD3(0.95, 0.90, 0.48),
        SIMD3(0.84, 0.62, 1.00),
        SIMD3(0.64, 0.86, 0.48),
    ]

    private(set) var geometry: FieldGeometry
    private(set) var fingers: [Int: Finger] = [:]
    private(set) var ripples: [FieldRipple] = []
    private var tapSizeRange: ClosedRange<Float> = 0.35...1.5
    private var settledAfter: TimeInterval = 0

    init(geometry: FieldGeometry) {
        self.geometry = geometry
    }

    func resize(geometry: FieldGeometry) {
        self.geometry = geometry
    }

    func reset(geometry: FieldGeometry) {
        self.geometry = geometry
        fingers.removeAll()
        ripples.removeAll()
    }

    func keepAnimating(until time: TimeInterval) {
        settledAfter = max(settledAfter, time)
    }

    func isAnimating(at time: TimeInterval) -> Bool {
        time < settledAfter
    }

    /// Update active contacts (in physical millimeters). Missing identifiers
    /// are treated as lifted fingers and spawn a ripple if they were a tap.
    func ingest(_ contacts: [FieldContact], at time: TimeInterval) {
        for contact in contacts {
            if var finger = fingers[contact.identifier] {
                update(&finger, with: contact, at: time)
                fingers[contact.identifier] = finger
            } else {
                fingers[contact.identifier] = Finger(
                    slot: nextSlot(),
                    position: contact.position,
                    size: contact.size,
                    isTouching: contact.isTouching,
                    lastSeen: time,
                    touchBegan: time,
                    touchOrigin: contact.position,
                    peakSize: contact.size
                )
            }
        }

        let present = Set(contacts.map(\.identifier))
        for (identifier, finger) in fingers where !present.contains(identifier) {
            if finger.isTouching { lift(finger, at: time) }
            fingers[identifier] = nil
        }
        keepAnimating(until: time + Self.settleDuration)
    }

    /// Clear all contacts without spawning tap ripples (e.g. on touchesCancelled).
    func cancelAll(at time: TimeInterval) {
        fingers.removeAll()
        keepAnimating(until: time + Self.settleDuration)
    }

    func encodeState(
        at time: TimeInterval,
        fingers fingerStates: inout [FieldFingerState],
        ripples rippleStates: inout [FieldRippleState]
    ) -> (fingerCount: Int, rippleCount: Int) {
        ripples.removeAll { !$0.isAlive(at: time) }
        if !fingers.isEmpty || !ripples.isEmpty {
            keepAnimating(until: time + Self.settleDuration)
        }

        let visibleFingers = fingers.values.prefix(Self.maximumFingers)
        for (index, finger) in visibleFingers.enumerated() {
            fingerStates[index] = FieldFingerState(
                color: SIMD4(Self.color(forSlot: finger.slot), 1),
                position: finger.position,
                velocity: Self.velocity(of: finger, at: time),
                size: finger.size,
                isTouching: finger.isTouching ? 1 : 0
            )
        }
        let visibleRipples = ripples.prefix(Self.maximumRipples)
        for (index, ripple) in visibleRipples.enumerated() {
            rippleStates[index] = FieldRippleState(
                color: SIMD4(ripple.color, 1),
                center: ripple.center,
                radius: ripple.radius(at: time),
                amplitude: ripple.amplitude(at: time)
            )
        }
        return (visibleFingers.count, visibleRipples.count)
    }

    /// A finger resting on the glass produces no more touch events, so its last
    /// measured speed would drag the dots forever. Let it die away instead.
    static func velocity(of finger: Finger, at time: TimeInterval) -> SIMD2<Float> {
        let idle = Float(max(0, time - finger.lastSeen - 0.02))
        return finger.velocity * exp(-idle / 0.05)
    }

    private func update(_ finger: inout Finger, with contact: FieldContact, at time: TimeInterval) {
        let elapsed = Float(time - finger.lastSeen)
        if elapsed > 0.001 {
            let measured = (contact.position - finger.position) / elapsed
            finger.velocity += (measured - finger.velocity) * min(1, 40 * elapsed)
        }

        if contact.isTouching && !finger.isTouching {
            finger.touchBegan = time
            finger.touchOrigin = contact.position
            finger.travel = 0
            finger.peakSize = 0
        } else if finger.isTouching && !contact.isTouching {
            lift(finger, at: time)
        }

        finger.position = contact.position
        finger.size = contact.size
        finger.isTouching = contact.isTouching
        finger.lastSeen = max(finger.lastSeen, time)
        if finger.isTouching {
            finger.travel = max(finger.travel, simd_distance(contact.position, finger.touchOrigin))
            finger.peakSize = max(finger.peakSize, contact.size)
        }
    }

    private func lift(_ finger: Finger, at time: TimeInterval) {
        guard time - finger.touchBegan < Self.tapMaximumDuration,
              finger.travel < Self.tapMaximumTravel,
              finger.peakSize > 0
        else { return }

        tapSizeRange = min(tapSizeRange.lowerBound, finger.peakSize)...max(tapSizeRange.upperBound, finger.peakSize)
        let span = max(tapSizeRange.upperBound - tapSizeRange.lowerBound, 0.001)
        let normalized = (finger.peakSize - tapSizeRange.lowerBound) / span
        let strength = min(max(normalized, 0.2), 1.0)

        if ripples.count == Self.maximumRipples {
            ripples.removeFirst()
        }
        ripples.append(
            FieldRipple(
                center: finger.touchOrigin,
                color: Self.color(forSlot: finger.slot),
                birth: time,
                strength: strength
            )
        )
    }

    private func nextSlot() -> Int {
        let usedSlots = Set(fingers.values.map(\.slot))
        var slot = 0
        while usedSlots.contains(slot) {
            slot += 1
        }
        return slot
    }

    static func color(forSlot slot: Int) -> SIMD3<Float> {
        palette[slot % palette.count]
    }
}
