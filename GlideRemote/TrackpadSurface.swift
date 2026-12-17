//
//  TrackpadSurface.swift
//  Glide (iOS remote)
//
//  The heart of the app: a raw multi-touch surface. We handle touchesBegan/
//  Moved/Ended directly instead of using gesture recognizers because that's
//  the only way to get true trackpad feel — instant relative movement,
//  two-finger scroll, tap / two-finger-tap clicks, and tap-and-a-half drag.
//
//  Gestures
//  ────────
//  • one-finger move ............ cursor movement
//  • one-finger tap ............. left click
//  • two-finger tap ............. right click
//  • two-finger drag ............ scroll
//  • double-tap then drag ....... click-and-drag (selection / move)
//  • three-finger swipe up ...... Mission Control (⌃↑)
//  • three-finger swipe down .... App Exposé (⌃↓)
//  • three-finger swipe ← / → ... switch Space (⌃→ / ⌃←, like a Mac trackpad)
//

import SwiftUI
import UIKit

struct TrackpadSurface: UIViewRepresentable {
    /// Every event the surface produces is pushed out through this closure.
    let send: (GlideMessage) -> Void

    func makeUIView(context: Context) -> TouchpadUIView {
        let view = TouchpadUIView()
        view.send = send
        return view
    }

    func updateUIView(_ uiView: TouchpadUIView, context: Context) {
        uiView.send = send
    }
}

final class TouchpadUIView: UIView {
    var send: ((GlideMessage) -> Void)?

    // Thresholds tuned to feel like a real trackpad.
    private let tapMaxDuration: TimeInterval = 0.25
    private let tapMaxMovement: CGFloat = 12
    private let tapDragWindow: TimeInterval = 0.3

    // Momentum (inertial) scrolling tuning.
    private let minFlingSpeed: CGFloat = 130      // pts/s needed to fling
    private let momentumStopSpeed: CGFloat = 8    // pts/s at which inertia ends
    private let momentumDecayPerSecond: CGFloat = 4.6 // higher = shorter glide
    private let maxFlingGap: TimeInterval = 0.07  // lift must follow motion quickly

    // Per-gesture state.
    private var gestureActive = false
    private var startTime = ProcessInfo.processInfo.systemUptime
    private var maxTouchCount = 0
    private var totalMovement: CGFloat = 0
    private var lastSingle: CGPoint = .zero
    private var lastCentroid: CGPoint = .zero
    private var isDragging = false
    private var lastTapEndTime: TimeInterval = -1

    /// Once two fingers touch, the gesture is "scroll": we ignore any
    /// single-finger movement for the rest of it so that lifting one finger
    /// slightly before the other can't jump the cursor.
    private var engagedMultiFinger = false

    /// Three-finger swipe: fires once per gesture as soon as the fingers have
    /// travelled far enough, so it feels as quick as the real thing.
    private let swipeDistance: CGFloat = 45
    private var engagedThreeFinger = false
    private var swipeFired = false
    private var swipeTravel = CGVector.zero

    // Inertial-scroll bookkeeping.
    private var scrollVelocity = CGVector.zero
    private var lastScrollTime: TimeInterval = 0
    private var momentumLink: CADisplayLink?

    override init(frame: CGRect) {
        super.init(frame: frame)
        isMultipleTouchEnabled = true
        backgroundColor = .clear
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError() }

    private func now() -> TimeInterval { ProcessInfo.processInfo.systemUptime }

    /// When the digitizer sampled this touch, which is steadier than when
    /// UIKit got round to delivering it. The Mac paces playback by it.
    private func stamp(_ event: UIEvent?) -> UInt16 {
        GlideClock.stamp(event?.timestamp ?? now())
    }

    private func activeTouches(_ event: UIEvent?) -> [UITouch] {
        (event?.allTouches ?? []).filter { $0.phase != .ended && $0.phase != .cancelled }
    }

    private func centroid(of touches: [UITouch]) -> CGPoint {
        guard !touches.isEmpty else { return .zero }
        var sum = CGPoint.zero
        for t in touches { let p = t.location(in: self); sum.x += p.x; sum.y += p.y }
        return CGPoint(x: sum.x / CGFloat(touches.count), y: sum.y / CGFloat(touches.count))
    }

    // MARK: - Touch lifecycle

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) {
        // Any new touch cancels an in-flight inertial scroll.
        stopMomentum()

        let active = activeTouches(event)

        if !gestureActive {
            // Brand-new gesture: reset accumulators.
            gestureActive = true
            startTime = now()
            maxTouchCount = 0
            totalMovement = 0
            engagedMultiFinger = false
            engagedThreeFinger = false
            swipeFired = false

            // Tap-and-a-half: a fresh single touch right after a tap starts a drag.
            if active.count == 1, now() - lastTapEndTime < tapDragWindow {
                isDragging = true
                send?(.mouseDown(.left))
                Haptics.click()
            }
        }

        if active.count >= 2 { engagedMultiFinger = true }
        if active.count >= 3 && !engagedThreeFinger {
            engagedThreeFinger = true
            swipeTravel = .zero
        }
        maxTouchCount = max(maxTouchCount, active.count)
        lastSingle = active.first?.location(in: self) ?? .zero
        lastCentroid = centroid(of: active)
    }

    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) {
        let active = activeTouches(event)
        guard !active.isEmpty else { return }
        maxTouchCount = max(maxTouchCount, active.count)

        if engagedThreeFinger {
            // Three fingers → a system swipe, never a scroll. Travel adds up
            // centroid deltas, which re-baseline whenever a finger lands or
            // lifts, so a fourth finger can't fake a swipe.
            let c = centroid(of: active)
            let dx = c.x - lastCentroid.x, dy = c.y - lastCentroid.y
            lastCentroid = c
            guard active.count >= 3, !swipeFired else { return }
            swipeTravel.dx += dx
            swipeTravel.dy += dy
            totalMovement = abs(swipeTravel.dx) + abs(swipeTravel.dy)
            guard max(abs(swipeTravel.dx), abs(swipeTravel.dy)) >= swipeDistance else { return }
            swipeFired = true
            let key: GlideSpecialKey
            if abs(swipeTravel.dx) > abs(swipeTravel.dy) {
                key = swipeTravel.dx < 0 ? .right : .left   // fingers left → next Space
            } else {
                key = swipeTravel.dy < 0 ? .up : .down
            }
            send?(.key(key, .control))
            Haptics.click()
        } else if active.count >= 2 {
            // Two fingers → scroll by centroid delta.
            engagedMultiFinger = true
            let c = centroid(of: active)
            let dx = c.x - lastCentroid.x
            let dy = c.y - lastCentroid.y
            lastCentroid = c
            totalMovement += abs(dx) + abs(dy)
            if dx != 0 || dy != 0 {
                send?(.scroll(dx: Float(dx), dy: Float(dy), t: stamp(event)))
                trackScrollVelocity(dx: dx, dy: dy)
            }
        } else if !engagedMultiFinger {
            // One finger → relative pointer movement (or drag if armed). Skipped
            // entirely once the gesture has been a two-finger scroll, so a
            // trailing finger during lift-off can't nudge the cursor.
            // Every sample the digitizer took since the last frame (about
            // twice the display rate), each with its own time, so the Mac
            // can replay the stroke at the pace it was drawn. The client
            // packs one frame's samples into a single datagram.
            let touch = active[0]
            let samples = event?.coalescedTouches(for: touch) ?? [touch]
            for sample in samples {
                let p = sample.location(in: self)
                let dx = p.x - lastSingle.x
                let dy = p.y - lastSingle.y
                lastSingle = p
                totalMovement += abs(dx) + abs(dy)
                if dx != 0 || dy != 0 {
                    send?(.move(dx: Float(dx), dy: Float(dy), t: GlideClock.stamp(sample.timestamp)))
                }
            }
        }
    }

    /// Blends instantaneous scroll speed into a smoothed velocity used for
    /// inertial scrolling after lift-off.
    private func trackScrollVelocity(dx: CGFloat, dy: CGFloat) {
        let t = now()
        let dt = t - lastScrollTime
        lastScrollTime = t
        guard dt > 0, dt < 0.1 else { scrollVelocity = .zero; return }
        let instantaneous = CGVector(dx: dx / CGFloat(dt), dy: dy / CGFloat(dt))
        scrollVelocity = CGVector(dx: scrollVelocity.dx * 0.35 + instantaneous.dx * 0.65,
                                  dy: scrollVelocity.dy * 0.35 + instantaneous.dy * 0.65)
    }

    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
        let remaining = activeTouches(event)
        guard remaining.isEmpty else {
            // Some fingers are still down — re-baseline so the next delta is clean.
            lastSingle = remaining.first?.location(in: self) ?? lastSingle
            lastCentroid = centroid(of: remaining)
            return
        }

        let duration = now() - startTime
        let wasTap = duration < tapMaxDuration && totalMovement < tapMaxMovement

        if isDragging {
            send?(.mouseUp(.left))
            isDragging = false
            Haptics.soft()
        } else if engagedThreeFinger {
            // Swipe already fired (or didn't travel far enough): nothing else.
        } else if wasTap {
            if maxTouchCount >= 2 {
                send?(.click(.right))
                Haptics.click()
            } else {
                send?(.click(.left))
                Haptics.tap()
                lastTapEndTime = now()   // arm the tap-and-a-half window
            }
        } else if engagedMultiFinger {
            startMomentumIfNeeded()
        }

        gestureActive = false
        maxTouchCount = 0
        engagedMultiFinger = false
        engagedThreeFinger = false
    }

    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
        if isDragging {
            send?(.mouseUp(.left))
            isDragging = false
        }
        gestureActive = false
        maxTouchCount = 0
        engagedMultiFinger = false
        engagedThreeFinger = false
    }

    // MARK: - Inertial scrolling

    private func startMomentumIfNeeded() {
        let speed = (scrollVelocity.dx * scrollVelocity.dx + scrollVelocity.dy * scrollVelocity.dy).squareRoot()
        // Only fling if the fingers were still moving fast at the moment of lift.
        guard speed >= minFlingSpeed, now() - lastScrollTime < maxFlingGap else {
            scrollVelocity = .zero
            return
        }
        let link = CADisplayLink(target: self, selector: #selector(momentumTick(_:)))
        link.add(to: .main, forMode: .common)
        momentumLink = link
    }

    @objc private func momentumTick(_ link: CADisplayLink) {
        let dt = CGFloat(link.targetTimestamp - link.timestamp)
        // Exponential decay, frame-rate independent.
        let decay = exp(-momentumDecayPerSecond * dt)
        scrollVelocity.dx *= decay
        scrollVelocity.dy *= decay

        let speed = (scrollVelocity.dx * scrollVelocity.dx + scrollVelocity.dy * scrollVelocity.dy).squareRoot()
        if speed < momentumStopSpeed {
            stopMomentum()
            return
        }
        send?(.scroll(dx: Float(scrollVelocity.dx * dt), dy: Float(scrollVelocity.dy * dt),
                      t: GlideClock.stamp(link.targetTimestamp)))
    }

    private func stopMomentum() {
        momentumLink?.invalidate()
        momentumLink = nil
        scrollVelocity = .zero
    }

    deinit { momentumLink?.invalidate() }
}
