import XCTest

final class TrackpadAccelerationTests: XCTestCase {

    func testParametricCurveIsMonotonic() {
        let curve = TrackpadCurveSource.current()
        var previous = 0.0
        for speed in stride(from: 0.5, through: 120.0, by: 2.5) {
            let value = curve.multiplier(speed)
            XCTAssertGreaterThan(value, previous, "Curve output should increase monotonically at speed \(speed)")
            previous = value
        }
    }

    func testVelocitySmoothingResetsOnReversal() {
        let curve = TrackpadCurveSource.current()
        let accel = PointerAcceleration(curve: curve)
        accel.sensitivity = 2.0

        // Build up high speed moving right.
        var fastGain = 0.0
        for _ in 0..<6 {
            fastGain = accel.gain(dx: 20, dy: 0, span: 0.004)
        }
        // Immediately reverse direction at slow speed: smoothing must reset
        // rather than carrying the fast rightward gain into the slow leftward step.
        let slowReverseGain = accel.gain(dx: -0.5, dy: 0, span: 0.008)
        let freshSlowGain = PointerAcceleration(curve: curve).gain(dx: -0.5, dy: 0, span: 0.008)

        XCTAssertGreaterThan(fastGain, slowReverseGain)
        XCTAssertEqual(slowReverseGain, freshSlowGain, accuracy: 1e-6)
    }

    func testScrollCurveProducesPositiveGain() {
        let accel = PointerAcceleration(curve: TrackpadCurveSource.scroll())
        let slow = accel.gain(dx: 0, dy: 1, span: 0.008)
        let fast = accel.gain(dx: 0, dy: 25, span: 0.008)
        XCTAssertGreaterThan(slow, 0)
        XCTAssertGreaterThan(fast, slow)
    }
}
