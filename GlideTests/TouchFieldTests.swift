import XCTest
import simd

final class TouchFieldTests: XCTestCase {

    func testGPUStructLayoutsMatchMetalShader() {
        // Must match Dot, FingerState, RippleState, and FieldUniforms in TouchField.msl.
        XCTAssertEqual(MemoryLayout<FieldDot>.stride, 48)
        XCTAssertEqual(MemoryLayout<FieldDot>.offset(of: \.rest), 0)
        XCTAssertEqual(MemoryLayout<FieldDot>.offset(of: \.offset), 8)
        XCTAssertEqual(MemoryLayout<FieldDot>.offset(of: \.velocity), 16)
        XCTAssertEqual(MemoryLayout<FieldDot>.offset(of: \.heat), 32)

        XCTAssertEqual(MemoryLayout<FieldFingerState>.stride, 48)
        XCTAssertEqual(MemoryLayout<FieldFingerState>.offset(of: \.color), 0)
        XCTAssertEqual(MemoryLayout<FieldFingerState>.offset(of: \.position), 16)
        XCTAssertEqual(MemoryLayout<FieldFingerState>.offset(of: \.velocity), 24)
        XCTAssertEqual(MemoryLayout<FieldFingerState>.offset(of: \.size), 32)
        XCTAssertEqual(MemoryLayout<FieldFingerState>.offset(of: \.isTouching), 36)

        XCTAssertEqual(MemoryLayout<FieldRippleState>.stride, 32)
        XCTAssertEqual(MemoryLayout<FieldRippleState>.offset(of: \.color), 0)
        XCTAssertEqual(MemoryLayout<FieldRippleState>.offset(of: \.center), 16)
        XCTAssertEqual(MemoryLayout<FieldRippleState>.offset(of: \.radius), 24)
        XCTAssertEqual(MemoryLayout<FieldRippleState>.offset(of: \.amplitude), 28)

        XCTAssertEqual(MemoryLayout<FieldUniforms>.stride, 48)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.viewportSize), 0)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.pixelsPerPoint), 8)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.pointsPerMillimeter), 12)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.deltaTime), 16)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.riseRate), 20)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.fallRate), 24)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.substeps), 28)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.fingerCount), 32)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.rippleCount), 36)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.reduceMotion), 40)
        XCTAssertEqual(MemoryLayout<FieldUniforms>.offset(of: \.dotCount), 44)
    }

    func testGeometryClipsDotsInsideRoundedCorners() {
        let geometry = FieldGeometry(size: SIMD2(60, 93), cornerRadius: 28.0 / 6.0)
        let dots = geometry.restPositions()
        XCTAssertFalse(dots.isEmpty)
        for dot in dots {
            XCTAssertTrue(geometry.contains(dot, inset: FieldGeometry.defaultCornerInset))
        }
        // Extreme corners outside the rounded arc must be excluded.
        XCTAssertFalse(geometry.contains(SIMD2(0.5, 0.5), inset: FieldGeometry.defaultCornerInset))
        XCTAssertFalse(geometry.contains(SIMD2(59.5, 92.5), inset: FieldGeometry.defaultCornerInset))
    }

    func testQuickTapSpawnsRippleAndSlowPressDoesNot() {
        let field = TouchField(geometry: FieldGeometry(size: SIMD2(60, 90)))
        field.ingest([FieldContact(identifier: 1, position: SIMD2(30, 45), size: 1.1)], at: 1.0)
        field.ingest([], at: 1.08)

        XCTAssertTrue(field.fingers.isEmpty)
        XCTAssertEqual(field.ripples.count, 1)

        // Long press (> tapMaximumDuration) should not spawn a second ripple.
        field.ingest([FieldContact(identifier: 2, position: SIMD2(30, 45), size: 1.0)], at: 2.0)
        field.ingest([], at: 2.0 + TouchField.tapMaximumDuration + 0.1)
        XCTAssertEqual(field.ripples.count, 1)
    }

    func testSlideAndCancelDoNotSpawnRipples() {
        let field = TouchField(geometry: FieldGeometry(size: SIMD2(60, 90)))
        field.ingest([FieldContact(identifier: 1, position: SIMD2(10, 40))], at: 0)
        field.ingest([FieldContact(identifier: 1, position: SIMD2(40, 40))], at: 0.05)
        field.ingest([], at: 0.1)
        XCTAssertTrue(field.ripples.isEmpty)

        field.ingest([FieldContact(identifier: 2, position: SIMD2(20, 20))], at: 1.0)
        field.cancelAll(at: 1.05)
        XCTAssertTrue(field.fingers.isEmpty)
        XCTAssertTrue(field.ripples.isEmpty)
    }

    func testMultiFingerSlotsAndEncodingCap() {
        let field = TouchField(geometry: FieldGeometry(size: SIMD2(60, 90)))
        let contacts = (0..<24).map { FieldContact(identifier: $0, position: SIMD2(30, 45)) }
        field.ingest(contacts, at: 0)

        var fingerStates = [FieldFingerState](repeating: FieldFingerState(), count: TouchField.maximumFingers)
        var rippleStates = [FieldRippleState](repeating: FieldRippleState(), count: TouchField.maximumRipples)
        let counts = field.encodeState(at: 0, fingers: &fingerStates, ripples: &rippleStates)

        XCTAssertEqual(counts.fingerCount, TouchField.maximumFingers)
        XCTAssertEqual(Set(field.fingers.values.map(\.slot)).count, 24)
    }

    func testVelocityDiesAwayWhenAFingerStopsMoving() throws {
        let field = TouchField(geometry: FieldGeometry(size: SIMD2(60, 90)))
        field.ingest([FieldContact(identifier: 1, position: SIMD2(10, 40))], at: 0)
        field.ingest([FieldContact(identifier: 1, position: SIMD2(20, 40))], at: 0.05)
        let finger = try XCTUnwrap(field.fingers[1])
        XCTAssertEqual(TouchField.velocity(of: finger, at: 0.05), finger.velocity)
        XCTAssertGreaterThan(finger.velocity.x, 100)
        XCTAssertLessThan(TouchField.velocity(of: finger, at: 0.5).x, 1)
    }

    func testSettleTimerTurnsOffAnimationAtRest() {
        let field = TouchField(geometry: FieldGeometry(size: SIMD2(60, 90)))
        field.ingest([FieldContact(identifier: 1, position: SIMD2(10, 20))], at: 10.0)
        field.ingest([FieldContact(identifier: 1, position: SIMD2(30, 20))], at: 10.2)
        field.ingest([], at: 10.4)

        XCTAssertTrue(field.isAnimating(at: 10.4 + TouchField.settleDuration - 0.05))
        XCTAssertFalse(field.isAnimating(at: 10.4 + TouchField.settleDuration + 0.05))
    }
}
