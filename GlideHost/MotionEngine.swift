//
//  MotionEngine.swift
//  Glide (macOS host)
//
//  Owns everything on the input hot path, all on one serial high-priority
//  queue: decoding both channels, the jitter buffer, pointer acceleration and
//  posting events. Nothing here waits on the main thread.
//

import Foundation
import os

private let log = Logger(subsystem: "com.d4mr.glide.mac", category: "motion")

final class MotionEngine: @unchecked Sendable {

    let queue = DispatchQueue(label: "glide.input", qos: .userInteractive)

    /// Called on the queue when a phone says hello on its control channel.
    var onHello: ((_ session: UInt8, _ name: String) -> Void)?

    private let injector = EventInjector()
    private let playout = MotionPlayout()
    private var acceleration: [UInt8: PointerAcceleration] = [:]
    private var decoders: [UInt8: GlideFrameDecoder] = [:]
    private var greeted: Set<UInt8> = []
    private var timer: DispatchSourceTimer?
    private var idleTicks = 0

    // Settings, set from the main actor via `configure`.
    private var sensitivity = 2.0
    /// Jitter buffer on: smoother under clumpy Wi-Fi, but ~10 ms later.
    /// Off: every sample is applied the moment it arrives.
    private var smoothing = false
    /// Off-mode bookkeeping: the last sample time per phone and kind, for
    /// velocity (unwrapped from the 16-bit stamps).
    private var lastStamp: [UInt8: [MotionKind: UInt16]] = [:]

    func configure(sensitivity: Double, scrollSpeed: Double, naturalScrolling: Bool, smoothing: Bool) {
        queue.async {
            if self.smoothing && !smoothing {
                for id in self.greeted { self.emit(self.playout.flush(source: id)) }
            }
            self.smoothing = smoothing
            self.sensitivity = sensitivity
            for a in self.acceleration.values { a.sensitivity = sensitivity }
            self.injector.scrollSpeed = scrollSpeed
            self.injector.naturalScrolling = naturalScrolling
        }
    }

    private static func now() -> Double { ProcessInfo.processInfo.systemUptime }

    // MARK: Input (call on `queue`)

    /// Bytes from a control (TCP) stream.
    func ingestControl(_ data: Data, session: UInt8) {
        let arrival = Self.now()
        var decoder = decoders[session] ?? GlideFrameDecoder()
        decoder.append(data)
        while let message = decoder.next() {
            if case let .hello(name, _) = message {
                greeted.insert(session)
                onHello?(session, name)
            } else if greeted.contains(session) {
                handle(message, from: session, arrival: arrival)
            }
        }
        decoders[session] = decoder
    }

    /// One datagram from a bound motion (UDP) channel.
    func ingestMotion(_ data: Data, session: UInt8) {
        let arrival = Self.now()
        var decoder = GlideFrameDecoder()
        decoder.append(data)
        while let message = decoder.next() {
            switch message {
            case .move, .scroll, .mouseDown, .mouseUp:
                handle(message, from: session, arrival: arrival)
            default:
                break   // anything else must come over the reliable channel
            }
        }
    }

    func endSession(_ session: UInt8) {
        queue.async {
            self.emit(self.playout.flush(source: session))
            self.playout.remove(source: session)
            self.acceleration[session] = nil
            self.decoders[session] = nil
            self.lastStamp[session] = nil
            self.greeted.remove(session)
        }
    }

    private func handle(_ message: GlideMessage, from session: UInt8, arrival: Double) {
        switch message {
        case let .move(dx, dy, t):
            let accel = acceleration[session] ?? {
                // Read fresh per phone, so a change to Trackpad speed in
                // System Settings applies from the next connection.
                let a = PointerAcceleration(curve: TrackpadCurveSource.current())
                a.sensitivity = sensitivity
                acceleration[session] = a; return a
            }()
            guard smoothing else {
                playout.observe(source: session, stamp: t, arrival: arrival)
                logStatsIfDue(arrival)
                let span = immediateSpan(session, .move, t)
                let g = accel.gain(dx: Double(dx), dy: Double(dy), span: span)
                injector.moveCursor(dx: Double(dx) * g, dy: Double(dy) * g)
                return
            }
            playout.push(source: session, kind: .move, dx: Double(dx), dy: Double(dy),
                         stamp: t, arrival: arrival) { accel.gain(dx: $0, dy: $1, span: $2) }
            startTicking()
        case let .scroll(dx, dy, t):
            guard smoothing else {
                _ = immediateSpan(session, .scroll, t)
                injector.scroll(dx: Double(dx), dy: Double(dy))
                return
            }
            playout.push(source: session, kind: .scroll, dx: Double(dx), dy: Double(dy),
                         stamp: t, arrival: arrival)
            startTicking()
        case .ping, .bind, .hello, .welcome:
            break
        default:
            // A discrete event: finish this phone's pending motion first, so a
            // click lands exactly where the finger stopped.
            emit(playout.flush(source: session))
            injector.apply(message)
        }
    }

    /// Finger time since this phone's previous sample of the same kind.
    private func immediateSpan(_ session: UInt8, _ kind: MotionKind, _ t: UInt16) -> Double {
        defer { lastStamp[session, default: [:]][kind] = t }
        guard let last = lastStamp[session]?[kind] else { return MotionPlayout.defaultSpan }
        let gap = GlideClock.delta(from: last, to: t)
        return gap > 0 && gap <= MotionPlayout.maxSpan ? gap : MotionPlayout.defaultSpan
    }

    /// Current smoothing delay per phone, in milliseconds.
    func smoothing(_ done: @escaping ([UInt8: Int]) -> Void) {
        queue.async {
            var out: [UInt8: Int] = [:]
            for id in self.greeted {
                if let m = self.playout.margin(for: id) { out[id] = Int((m * 1000).rounded()) }
            }
            done(out)
        }
    }

    // MARK: Playout tick

    private func startTicking() {
        idleTicks = 0
        guard timer == nil else { return }
        let timer = DispatchSource.makeTimerSource(flags: .strict, queue: queue)
        timer.schedule(deadline: .now(), repeating: .microseconds(4000), leeway: .microseconds(200))
        timer.setEventHandler { [weak self] in self?.tick() }
        timer.resume()
        self.timer = timer
    }

    private var lastStatsLog = 0.0

    private func tick() {
        let now = Self.now()
        emit(playout.advance(to: now))
        logStatsIfDue(now)
        if playout.hasPending {
            idleTicks = 0
        } else {
            idleTicks += 1
            if idleTicks > 100 {   // 0.4 s of nothing: stop waking up
                timer?.cancel()
                timer = nil
            }
        }
    }

    private func logStatsIfDue(_ now: Double) {
        guard now - lastStatsLog >= 2 else { return }
        lastStatsLog = now
        logStats()
    }

    /// Every 2 s while motion flows. Read with:
    /// /usr/bin/log stream --predicate 'subsystem == "com.d4mr.glide.mac"'
    private func logStats() {
        for id in greeted.sorted() {
            guard let s = playout.takeStats(for: id), s.packets > 0 else { continue }
            func ms(_ v: Double) -> String { String(format: "%.1f", v * 1000) }
            log.info("""
                phone \(id, privacy: .public): smoothing \(self.smoothing ? ms(s.margin) + " ms" : "off", privacy: .public), \
                lateness p50 \(ms(s.latenessP50), privacy: .public) p95 \(ms(s.latenessP95), privacy: .public) \
                max \(ms(s.latenessMax), privacy: .public) ms, sample span \(ms(s.span), privacy: .public) ms, \
                \(s.packets, privacy: .public) samples/2s, \(s.late, privacy: .public) late
                """)
        }
    }

    private func emit(_ out: MotionOutput) {
        if out.moveX != 0 || out.moveY != 0 { injector.moveCursor(dx: out.moveX, dy: out.moveY) }
        if out.scrollX != 0 || out.scrollY != 0 { injector.scroll(dx: out.scrollX, dy: out.scrollY) }
    }
}
