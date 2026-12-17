//
//  MotionPlayout.swift
//  Glide (macOS host)
//
//  Wi-Fi delivers packets in clumps: three moves inside a millisecond, then
//  nothing for 20 ms. Applying each one on arrival makes the cursor step
//  rather than glide. This is a small jitter buffer, the same idea a video
//  call uses for audio:
//
//    1. Every move and scroll carries the time the finger was sampled on
//       the phone. Per phone, we learn the mapping from its clock to ours
//       from the fastest packets seen recently (the minimum of arrival minus
//       sample time), and how late the rest tend to be (the jitter).
//    2. Each delta is scheduled at its sample time plus that mapping plus
//       a margin covering the jitter, then spread evenly across the span
//       the finger took to make it, so a 250 Hz tick emits a continuous
//       stream.
//    3. Discrete events (clicks, button down/up, keys) first flush
//       everything pending for that phone, so they land exactly where the
//       finger stopped.
//
//  Pure logic, no timers or event posting, so it can be tested on its own.
//  Not thread-safe: drive it from one queue.
//

import Foundation

struct MotionOutput {
    var moveX: Double = 0, moveY: Double = 0
    var scrollX: Double = 0, scrollY: Double = 0
    var isEmpty: Bool { moveX == 0 && moveY == 0 && scrollX == 0 && scrollY == 0 }
}

enum MotionKind { case move, scroll }

final class MotionPlayout {

    /// Smallest and largest playout margin, in seconds.
    static let minMargin = 0.004
    static let maxMargin = 0.045
    /// How long one sample spans if the previous one is too old to tell
    /// (the start of a stroke): one 120 Hz touch frame.
    static let defaultSpan = 1.0 / 120
    static let maxSpan = 0.034
    /// How much history the clock mapping and jitter estimate look at.
    static let window = 2.0

    private struct Segment {
        let kind: MotionKind
        let dx: Double, dy: Double
        let start: Double, end: Double   // local playout times
        var emitted: Double = 0          // fraction already played
    }

    /// Per-phone clock mapping and pending motion.
    private final class Source {
        var lastStamp: UInt16?
        var lastArrival = -Double.infinity
        var senderTime = 0.0              // unwrapped sample clock, seconds
        var lastSampleTime: [MotionKind: Double] = [:]
        var samples: [(arrival: Double, offset: Double)] = []
        /// Fastest offset in the window, refreshed with the jitter estimate.
        var minOffset = Double.infinity
        var lastEstimate = -Double.infinity
        var margin = MotionPlayout.minMargin * 2
        /// Typical time between samples. A sample's motion can only be
        /// spread over its span once it has arrived, so the margin has to
        /// cover the span on top of the network's lateness.
        var typicalSpan = MotionPlayout.defaultSpan
        var segments: [Segment] = []
        var lastPlayoutEnd: [MotionKind: Double] = [:]
        // Diagnostics since the last `takeStats`.
        var packets = 0
        var late = 0
    }

    struct Stats {
        var margin: Double, latenessP50: Double, latenessP95: Double, latenessMax: Double
        var span: Double, packets: Int, late: Int
    }

    /// Network picture for one phone over the last window; resets counters.
    func takeStats(for id: UInt8) -> Stats? {
        guard let source = sources[id], source.samples.count >= 8 else { return nil }
        let base = source.samples.map(\.offset).min()!
        let lateness = source.samples.map { $0.offset - base }.sorted()
        func q(_ f: Double) -> Double { lateness[min(lateness.count - 1, Int(Double(lateness.count) * f))] }
        let stats = Stats(margin: source.margin, latenessP50: q(0.5), latenessP95: q(0.95),
                          latenessMax: lateness.last!, span: source.typicalSpan,
                          packets: source.packets, late: source.late)
        source.packets = 0
        source.late = 0
        return stats
    }

    private var sources: [UInt8: Source] = [:]

    var hasPending: Bool { sources.values.contains { !$0.segments.isEmpty } }

    /// Current margin for a phone, for diagnostics.
    func margin(for source: UInt8) -> Double? { sources[source]?.margin }

    // MARK: Input

    /// Queues a delta sampled at `stamp` on the phone's clock, which reached
    /// us at local time `arrival`. Returns the span of finger time the delta
    /// covers, for velocity-based acceleration.
    /// `gain` scales the delta given the span of finger time it covers (for
    /// velocity-based pointer acceleration).
    @discardableResult
    func push(source id: UInt8, kind: MotionKind, dx rawDX: Double, dy rawDY: Double,
              stamp: UInt16, arrival: Double, recordClock: Bool = true,
              gain: (_ dx: Double, _ dy: Double, _ span: Double) -> Double = { _, _, _ in 1 }) -> Double {
        let source = sources[id] ?? { let s = Source(); sources[id] = s; return s }()

        let sampleTime = unwrap(source, stamp: stamp, arrival: arrival)

        // How long the finger took to make this delta.
        var span = Self.defaultSpan
        if let previous = source.lastSampleTime[kind] {
            let gap = sampleTime - previous
            if gap > 0 && gap <= Self.maxSpan {
                span = gap
                source.typicalSpan += (gap - source.typicalSpan) * 0.1
            }
        }
        // An out-of-order datagram (UDP can reorder) mustn't drag the
        // stroke's clock backwards.
        source.lastSampleTime[kind] = max(sampleTime, source.lastSampleTime[kind] ?? sampleTime)

        if recordClock { updateClock(source, sampleTime: sampleTime, arrival: arrival) }
        let g = gain(rawDX, rawDY, span)
        let dx = rawDX * g, dy = rawDY * g

        let offset = source.minOffset.isFinite ? source.minOffset : arrival - sampleTime
        var end = sampleTime + offset + source.margin
        var start = end - span
        // Never play back in time, and never overlap the previous segment:
        // a late packet starts now and plays out quickly.
        source.packets += 1
        let floor = max(arrival, source.lastPlayoutEnd[kind] ?? -.infinity)
        if start < floor {
            if arrival > start { source.late += 1 }
            let shift = floor - start
            start += shift
            end += min(shift, span * 0.5)   // squeeze late motion to catch up
            if end <= start { end = start + 0.001 }
        }
        source.lastPlayoutEnd[kind] = end
        source.segments.append(Segment(kind: kind, dx: dx, dy: dy, start: start, end: end))
        return span
    }

    /// Records a sample's timing without scheduling it (smoothing off), so
    /// the network stats stay available.
    /// Only the newest sample of a datagram feeds the clock (`recordClock`):
    /// the older ones in it were held back on the phone to share the packet,
    /// not delayed by the network, and would read as jitter.
    func observe(source id: UInt8, stamp: UInt16, arrival: Double, recordClock: Bool = true) {
        let source = sources[id] ?? { let s = Source(); sources[id] = s; return s }()
        let sampleTime = unwrap(source, stamp: stamp, arrival: arrival)
        source.packets += 1
        if recordClock { updateClock(source, sampleTime: sampleTime, arrival: arrival) }
    }

    /// Unwraps the 16-bit sender clock. After a pause longer than the clock
    /// window, the old samples are expired and the 16.4 s clock may have
    /// wrapped past half its range, so reset the clock mapping cleanly while
    /// keeping the learned margin and span.
    private func unwrap(_ source: Source, stamp: UInt16, arrival: Double) -> Double {
        if arrival - source.lastArrival > Self.window {
            source.lastStamp = nil
            source.lastSampleTime.removeAll()
            source.samples.removeAll()
            source.minOffset = .infinity
            source.lastEstimate = -Double.infinity
        }
        source.lastArrival = arrival
        if let last = source.lastStamp {
            source.senderTime += GlideClock.delta(from: last, to: stamp)
        }
        source.lastStamp = stamp
        return source.senderTime
    }

    private func updateClock(_ source: Source, sampleTime: Double, arrival: Double) {
        let offset = arrival - sampleTime
        source.samples.append((arrival, offset))
        source.minOffset = min(source.minOffset, offset)
        // Re-estimate at 20 Hz, not per sample: it sorts the whole window.
        guard arrival - source.lastEstimate >= 0.05 else { return }
        source.lastEstimate = arrival
        let cutoff = arrival - Self.window
        if let firstKept = source.samples.firstIndex(where: { $0.arrival >= cutoff }), firstKept > 0 {
            source.samples.removeFirst(firstKept)
        }
        source.minOffset = source.samples.map(\.offset).min()!
        guard source.samples.count >= 8 else { return }

        // Lateness of each packet relative to the fastest one in the window.
        let base = source.minOffset
        let lateness = source.samples.map { $0.offset - base }.sorted()
        let p95 = lateness[min(lateness.count - 1, Int(Double(lateness.count) * 0.95))]
        let target = min(Self.maxMargin, max(Self.minMargin, p95 + source.typicalSpan + 0.001))

        // Grow quickly when the network gets worse, shrink slowly after.
        // (Per 50 ms estimate: about what 0.25 and 0.02 per sample were.)
        let rate = target > source.margin ? 0.9 : 0.2
        source.margin += (target - source.margin) * rate
    }

    // MARK: Output

    /// Everything due by `now`, summed. Call it from a steady tick.
    func advance(to now: Double) -> MotionOutput {
        var out = MotionOutput()
        for source in sources.values where !source.segments.isEmpty {
            for i in source.segments.indices {
                let s = source.segments[i]
                let progress = now >= s.end ? 1 : max(0, (now - s.start) / (s.end - s.start))
                let step = progress - s.emitted
                guard step > 0 else { continue }
                source.segments[i].emitted = progress
                add(s, fraction: step, to: &out)
            }
            source.segments.removeAll { $0.emitted >= 1 }
        }
        return out
    }

    /// Plays out everything pending for one phone right away: before a click
    /// or button change, so it happens exactly where the finger stopped.
    func flush(source id: UInt8) -> MotionOutput {
        var out = MotionOutput()
        guard let source = sources[id] else { return out }
        for s in source.segments {
            add(s, fraction: 1 - s.emitted, to: &out)
        }
        source.segments.removeAll()
        for kind in [MotionKind.move, .scroll] { source.lastPlayoutEnd[kind] = nil }
        return out
    }

    func remove(source id: UInt8) { sources[id] = nil }

    private func add(_ s: Segment, fraction: Double, to out: inout MotionOutput) {
        switch s.kind {
        case .move:   out.moveX += s.dx * fraction;   out.moveY += s.dy * fraction
        case .scroll: out.scrollX += s.dx * fraction; out.scrollY += s.dy * fraction
        }
    }
}
