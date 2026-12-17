import XCTest

final class MotionPlayoutTests: XCTestCase {

    func testPlayoutConservesTotalMotionAndFlushDrainsRemainder() {
        let playout = MotionPlayout()
        let baseArrival = 100.0
        var t = 10.0

        for i in 0..<5 {
            t += 0.008
            playout.push(source: 1, kind: .move, dx: 10, dy: -4,
                         stamp: GlideClock.stamp(t), arrival: baseArrival + Double(i) * 0.008)
        }

        var sumX = 0.0, sumY = 0.0
        for step in 0..<10 {
            let out = playout.advance(to: baseArrival + Double(step) * 0.004)
            sumX += out.moveX
            sumY += out.moveY
        }
        let flushed = playout.flush(source: 1)
        sumX += flushed.moveX
        sumY += flushed.moveY

        XCTAssertEqual(sumX, 50, accuracy: 1e-6)
        XCTAssertEqual(sumY, -20, accuracy: 1e-6)
        XCTAssertFalse(playout.hasPending)
    }

    func testCoalescedSamplesDoNotInflateJitterMargin() {
        let playout = MotionPlayout()
        // Simulate 40 frames at 60 Hz, each packing 4 coalesced 240 Hz samples
        // arriving together with zero network jitter.
        for frame in 0..<40 {
            let arrival = 50.0 + Double(frame) * (1.0 / 60.0)
            for sub in 0..<4 {
                let sampleT = 1.0 + Double(frame) * (1.0 / 60.0) - Double(3 - sub) * (1.0 / 240.0)
                playout.push(source: 1, kind: .move, dx: 2, dy: 0,
                             stamp: GlideClock.stamp(sampleT), arrival: arrival,
                             recordClock: sub == 3)
            }
        }

        let stats = playout.takeStats(for: 1)
        XCTAssertNotNil(stats)
        XCTAssertLessThan(stats?.latenessP95 ?? 1, 0.001,
                          "Earlier coalesced samples should not appear as network lateness")
    }

    func testClockWrapAfterLongPauseDoesNotPinSampleSpan() {
        let playout = MotionPlayout()
        // First stroke around t = 1.0 s.
        playout.push(source: 1, kind: .move, dx: 4, dy: 0, stamp: GlideClock.stamp(1.000), arrival: 10.0)
        playout.push(source: 1, kind: .move, dx: 4, dy: 0, stamp: GlideClock.stamp(1.004), arrival: 10.004)
        _ = playout.flush(source: 1)

        // Pause for 10 seconds (> half of the 16.384 s 16-bit clock wrap).
        let span1 = playout.push(source: 1, kind: .move, dx: 4, dy: 0,
                                 stamp: GlideClock.stamp(11.000), arrival: 20.0)
        let span2 = playout.push(source: 1, kind: .move, dx: 4, dy: 0,
                                 stamp: GlideClock.stamp(11.004), arrival: 20.004)

        XCTAssertEqual(span1, MotionPlayout.defaultSpan, accuracy: 1e-6)
        XCTAssertEqual(span2, 0.004, accuracy: 0.0005,
                       "Sample #2 after a 10 s pause must recover the real 4 ms span")
    }
}
