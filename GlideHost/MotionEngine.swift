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

    /// Called on `queue` when a phone says hello on its control channel.
    private var helloHandler: (@Sendable (_ session: UInt8, _ name: String) -> Void)?

    func setOnHello(_ handler: @escaping @Sendable (_ session: UInt8, _ name: String) -> Void) {
        queue.async { self.helloHandler = handler }
    }

    private var watchMediaHandler: (@Sendable (_ session: UInt8, _ on: Bool) -> Void)?
    func setOnWatchMedia(_ handler: @escaping @Sendable (_ session: UInt8, _ on: Bool) -> Void) {
        queue.async { self.watchMediaHandler = handler }
    }

    private let injector = EventInjector()
    private let playout = MotionPlayout()
    private var acceleration: [UInt8: PointerAcceleration] = [:]
    private var scrollAcceleration: [UInt8: PointerAcceleration] = [:]
    /// Which phone currently holds each mouse button, so a disconnect mid-drag
    /// releases only that phone's button without disturbing another phone.
    private var buttonOwner: [GlideButton: UInt8] = [:]
    /// Accelerated moves from the datagram being decoded, posted as one
    /// event when it's done (smoothing off): one WindowServer round trip
    /// per packet instead of one per touch sample.
    private var pendingMove: (dx: Double, dy: Double)?
    private var decoders: [UInt8: GlideFrameDecoder] = [:]
    private var greeted: Set<UInt8> = []
    private var timer: DispatchSourceTimer?
    private var idleTicks = 0

    // Settings, set from the main actor via `configure`.
    private var sensitivity = 2.0
    /// Jitter buffer on: smoother under clumpy Wi-Fi, but ~10 ms later.
    /// Off: every sample is applied the moment it arrives.
    private var smoothing = false
    /// Off-mode bookkeeping: the last sample time (and arrival) per phone and
    /// kind, for velocity.
    private var lastStamp: [UInt8: [MotionKind: (stamp: UInt16, arrival: Double)]] = [:]

    func configure(sensitivity: Double, scrollSpeed: Double, naturalScrolling: Bool, smoothing: Bool) {
        queue.async {
            if self.smoothing && !smoothing {
                for id in self.greeted { self.emit(self.playout.flush(source: id), flushed: true) }
            }
            self.smoothing = smoothing
            self.sensitivity = sensitivity
            for a in self.acceleration.values { a.sensitivity = sensitivity }
            for a in self.scrollAcceleration.values { a.sensitivity = sensitivity }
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
                helloHandler?(session, name)
            } else if case let .watchMedia(on) = message {
                watchMediaHandler?(session, on)
            } else if greeted.contains(session) {
                handle(message, from: session, arrival: arrival, newestInPacket: true)
            }
        }
        flushMove()
        decoders[session] = decoder
    }

    /// One datagram from a bound motion (UDP) channel.
    func ingestMotion(_ data: Data, session: UInt8) {
        guard greeted.contains(session) else { return }
        let arrival = Self.now()
        var decoder = GlideFrameDecoder()
        decoder.append(data)
        var messages: [GlideMessage] = []
        while let message = decoder.next() {
            switch message {
            case .move, .scroll, .touchDown, .scrollEnd, .mouseDown, .mouseUp:
                messages.append(message)
            default:
                break   // anything else must come over the reliable channel
            }
        }
        for (i, message) in messages.enumerated() {
            handle(message, from: session, arrival: arrival, newestInPacket: i == messages.count - 1)
        }
        flushMove()
    }

    func endSession(_ session: UInt8) {
        queue.async {
            self.emit(self.playout.flush(source: session), flushed: true)
            self.playout.remove(source: session)
            self.acceleration[session] = nil
            self.scrollAcceleration[session] = nil
            self.lastScrollEnd[session] = nil
            if self.scrollOwner == session { self.endScrolling() }
            for (button, owner) in self.buttonOwner where owner == session {
                self.buttonOwner[button] = nil
                self.injector.releaseButton(button)
            }
            self.decoders[session] = nil
            self.lastStamp[session] = nil
            self.greeted.remove(session)
        }
    }

    private func handle(_ message: GlideMessage, from session: UInt8, arrival: Double,
                        newestInPacket: Bool) {
        switch message {
        case let .move(dx, dy, t):
            stopCoasting()
            let accel = acceleration[session] ?? {
                // Read fresh per phone, so a change to Trackpad speed in
                // System Settings applies from the next connection.
                let a = PointerAcceleration(curve: TrackpadCurveSource.current())
                a.sensitivity = sensitivity
                acceleration[session] = a; return a
            }()
            guard smoothing else {
                playout.observe(source: session, stamp: t, arrival: arrival, recordClock: newestInPacket)
                logStatsIfDue(arrival)
                let span = immediateSpan(session, .move, t, arrival: arrival)
                let g = accel.gain(dx: Double(dx), dy: Double(dy), span: span)
                let p = pendingMove ?? (0, 0)
                pendingMove = (p.dx + Double(dx) * g, p.dy + Double(dy) * g)
                return
            }
            playout.push(source: session, kind: .move, dx: Double(dx), dy: Double(dy),
                         stamp: t, arrival: arrival, recordClock: newestInPacket) { accel.gain(dx: $0, dy: $1, span: $2) }
            startTicking()
        case .touchDown:
            stopCoasting()
        case let .scrollEnd(t):
            // Fingers left the glass. Arrives on both channels; ignore the
            // second copy.
            flushMove()
            emit(playout.flush(source: session), flushed: true)
            if let last = lastScrollEnd[session], last.stamp == t, arrival - last.arrival < 1 { return }
            lastScrollEnd[session] = (t, arrival)
            endScrollGesture(session, t)
        case let .scroll(dx, dy, t):
            // A straggler from before the fingers lifted: sampled earlier than
            // the lift marker and arriving just after it. (Judged by arrival
            // too: the 16-bit finger clock wraps every 16 s.)
            if let end = lastScrollEnd[session], arrival - end.arrival < 0.25,
               GlideClock.delta(from: end.stamp, to: t) < 0 {
                return
            }
            flushMove()
            let accel = scrollAcceleration[session] ?? {
                let a = PointerAcceleration(curve: TrackpadCurveSource.scroll())
                a.sensitivity = sensitivity
                scrollAcceleration[session] = a; return a
            }()
            guard smoothing else {
                let span = immediateSpan(session, .scroll, t, arrival: arrival)
                let g = accel.gain(dx: Double(dx), dy: Double(dy), span: span)
                scrollSample(session, dx: Double(dx) * g, dy: Double(dy) * g, span: span, stamp: t)
                return
            }
            scrollStamp[session] = t
            playoutScrollSession = session
            playout.push(source: session, kind: .scroll, dx: Double(dx), dy: Double(dy),
                         stamp: t, arrival: arrival, recordClock: newestInPacket) { accel.gain(dx: $0, dy: $1, span: $2) }
            startTicking()
        case .bind, .hello, .welcome, .heartbeat:
            break
        default:
            // A discrete event: finish this phone's pending motion first, so a
            // click lands exactly where the finger stopped.
            flushMove()
            stopCoasting()
            emit(playout.flush(source: session), flushed: true)
            switch message {
            case let .mouseDown(button): if buttonOwner[button] == nil { buttonOwner[button] = session }
            case let .mouseUp(button):   buttonOwner[button] = nil
            default: break
            }
            injector.apply(message)
        }
    }

    private func flushMove() {
        guard let move = pendingMove else { return }
        pendingMove = nil
        injector.moveCursor(dx: move.dx, dy: move.dy)
    }

    // MARK: Scroll gestures

    /// Two-finger scrolls are posted as a gesture (began, changed, ended),
    /// and the fling after lift-off coasts here on the Mac, as macOS's own
    /// momentum phase: it doesn't depend on Wi-Fi, and fingers landing stop
    /// it at once.
    private enum ScrollMode { case idle, fingers, coasting }
    private var scrollMode = ScrollMode.idle
    private var scrollOwner: UInt8?
    private var scrollVelocity = (x: 0.0, y: 0.0)       // accelerated px/s
    private var scrollStamp: [UInt8: UInt16] = [:]       // last sample's finger time
    private var lastScrollArrival = 0.0
    private var lastScrollEnd: [UInt8: (stamp: UInt16, arrival: Double)] = [:]
    private var momentumStarted = false
    private var lastMomentumTick = 0.0
    private var scrollTimer: DispatchSourceTimer?
    private var playoutScrollSession: UInt8 = 0

    private static let minFlingSpeed = 160.0      // px/s at lift-off to coast
    private static let maxFlingGap = 0.07         // lift must follow motion this closely
    private static let momentumDecay = 4.6        // per second; higher = shorter coast
    private static let momentumStopSpeed = 10.0   // px/s
    /// Safety net if a scroll-end marker never arrives (e.g. phone crashed).
    private static let scrollTimeout = 0.15

    /// `measured` is false for motion released in a lump by a flush, whose
    /// true span is unknown: it moves the page but doesn't set the fling.
    private func scrollSample(_ session: UInt8, dx: Double, dy: Double, span: Double, stamp: UInt16?,
                              measured: Bool = true) {
        if let stamp { scrollStamp[session] = stamp }
        lastScrollArrival = Self.now()
        let stage: EventInjector.ScrollStage
        switch scrollMode {
        case .coasting:
            if momentumStarted { injector.endMomentum() }
            fallthrough
        case .idle:
            scrollMode = .fingers
            scrollOwner = session
            scrollVelocity = measured ? (dx / span, dy / span) : (0, 0)
            stage = .began
            startScrollTimer()
        case .fingers:
            if measured {
                let ix = dx / span, iy = dy / span
                scrollVelocity = (scrollVelocity.x * 0.35 + ix * 0.65, scrollVelocity.y * 0.35 + iy * 0.65)
            }
            stage = .changed
        }
        injector.scroll(dx: dx, dy: dy, stage: stage)
    }

    private func endScrollGesture(_ session: UInt8, _ t: UInt16) {
        guard scrollMode == .fingers else { return }
        injector.endScroll()
        let speed = (scrollVelocity.x * scrollVelocity.x + scrollVelocity.y * scrollVelocity.y).squareRoot()
        let gap = scrollStamp[session].map { GlideClock.delta(from: $0, to: t) } ?? 1
        if session == scrollOwner, speed >= Self.minFlingSpeed, gap >= 0, gap < Self.maxFlingGap {
            scrollMode = .coasting
            momentumStarted = false
            lastMomentumTick = Self.now()
        } else {
            scrollMode = .idle
            scrollOwner = nil
        }
    }

    private func stopCoasting() {
        guard scrollMode == .coasting else { return }
        if momentumStarted { injector.endMomentum() }
        scrollMode = .idle
        scrollOwner = nil
    }

    /// Ends whatever scroll is in flight (a phone left, settings changed).
    private func endScrolling() {
        switch scrollMode {
        case .fingers: injector.endScroll()
        case .coasting: if momentumStarted { injector.endMomentum() }
        case .idle: break
        }
        scrollMode = .idle
        scrollOwner = nil
    }

    private func startScrollTimer() {
        guard scrollTimer == nil else { return }
        let timer = DispatchSource.makeTimerSource(flags: .strict, queue: queue)
        timer.schedule(deadline: .now(), repeating: .microseconds(8333), leeway: .microseconds(300))
        timer.setEventHandler { [weak self] in self?.scrollTick() }
        timer.resume()
        scrollTimer = timer
    }

    private func scrollTick() {
        let now = Self.now()
        switch scrollMode {
        case .idle:
            scrollTimer?.cancel()
            scrollTimer = nil
        case .fingers:
            if now - lastScrollArrival > Self.scrollTimeout {
                injector.endScroll()
                scrollMode = .idle
                scrollOwner = nil
            }
        case .coasting:
            let dt = min(now - lastMomentumTick, 0.05)
            lastMomentumTick = now
            let decay = exp(-Self.momentumDecay * dt)
            scrollVelocity = (scrollVelocity.x * decay, scrollVelocity.y * decay)
            let speed = (scrollVelocity.x * scrollVelocity.x + scrollVelocity.y * scrollVelocity.y).squareRoot()
            guard speed >= Self.momentumStopSpeed else { stopCoasting(); return }
            injector.scroll(dx: scrollVelocity.x * dt, dy: scrollVelocity.y * dt,
                            stage: momentumStarted ? .momentum : .momentumBegan)
            momentumStarted = true
        }
    }

    /// Finger time since this phone's previous sample of the same kind.
    private func immediateSpan(_ session: UInt8, _ kind: MotionKind, _ t: UInt16, arrival: Double) -> Double {
        guard let last = lastStamp[session]?[kind] else {
            lastStamp[session, default: [:]][kind] = (t, arrival)
            return MotionPlayout.defaultSpan
        }
        let gap = GlideClock.delta(from: last.stamp, to: t)
        let stale = arrival - last.arrival > 0.25
        // An out-of-order datagram mustn't move the clock backwards, but after
        // a pause the 16-bit clock may have wrapped past half its 16.4 s range.
        if stale || gap > 0 { lastStamp[session, default: [:]][kind] = (t, arrival) }
        guard !stale, gap > 0, gap <= MotionPlayout.maxSpan else { return MotionPlayout.defaultSpan }
        return gap
    }


    /// Current smoothing delay per phone, in milliseconds.
    func smoothing(_ done: @escaping @Sendable ([UInt8: Int]) -> Void) {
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

    /// `flushed`: released early by a flush rather than played at the tick.
    private func emit(_ out: MotionOutput, flushed: Bool = false) {
        if out.moveX != 0 || out.moveY != 0 { injector.moveCursor(dx: out.moveX, dy: out.moveY) }
        if out.scrollX != 0 || out.scrollY != 0 {
            // Played out at the 4 ms tick; the owner is whichever phone is
            // scrolling (two at once is not a real use).
            scrollSample(playoutScrollSession, dx: out.scrollX, dy: out.scrollY, span: 0.004, stamp: nil,
                         measured: !flushed)
        }
    }
}
