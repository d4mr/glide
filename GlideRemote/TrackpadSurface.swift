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
    /// Sends what one touch frame queued, as a single packet.
    let flush: () -> Void
    @Binding var touching: Bool

    func makeUIView(context: Context) -> TouchpadUIView {
        let view = TouchpadUIView()
        view.send = send
        view.flush = flush
        view.onContact = { touching = $0 }
        return view
    }

    func updateUIView(_ uiView: TouchpadUIView, context: Context) {
        uiView.send = send
        uiView.flush = flush
    }
}

final class TouchpadUIView: UIView {
    var send: ((GlideMessage) -> Void)?
    var flush: (() -> Void)?
    var onContact: ((Bool) -> Void)?

    // Thresholds tuned to feel like a real trackpad.
    private let tapMaxDuration: TimeInterval = 0.25
    private let tapMaxMovement: CGFloat = 12
    private let tapDragWindow: TimeInterval = 0.3

    /// A finger moves this far before the cursor follows, so the squish of
    /// a tap doesn't nudge it off a small target. Kept tiny so aiming never
    /// feels sticky; the motion isn't lost, it's sent once past it.
    private let breakaway: CGFloat = 1.5

    // Per-gesture state.
    private var gestureActive = false
    private var startTime = ProcessInfo.processInfo.systemUptime
    private var maxTouchCount = 0
    private var totalMovement: CGFloat = 0
    private var lastSingle: CGPoint = .zero
    private var lastCentroid: CGPoint = .zero
    private var isDragging = false
    /// Tap-and-a-half: the touch after a tap is a drag if it moves, or the
    /// next click of a double tap if it lifts. Nothing is sent until then.
    private var dragArmed = false
    private var lastTapEndTime: TimeInterval = -1
    /// Single-finger motion held back until it passes `breakaway`.
    private var slop = CGVector.zero
    private var brokeAway = false

    /// Once two fingers touch, the gesture is "scroll": we ignore any
    /// single-finger movement for the rest of it so that lifting one finger
    /// slightly before the other can't jump the cursor.
    private var engagedMultiFinger = false
    /// True once this gesture has emitted at least one scroll delta, so
    /// lift-off sends `.scrollEnd` only when a scroll actually started.
    private var didSendScroll = false

    /// Three-finger swipe: fires once per gesture as soon as the fingers have
    /// travelled far enough, so it feels as quick as the real thing.
    private let swipeDistance: CGFloat = 45
    private var engagedThreeFinger = false
    private var swipeFired = false
    private var swipeTravel = CGVector.zero

    /// Runs only while a finger is down, asking for 120 Hz: on ProMotion
    /// phones touches are delivered at the display's rate, which otherwise
    /// idles at 60 Hz on a screen where nothing animates.
    private var frameLink: CADisplayLink?

    /// Reactive Metal dot-matrix visualizer driven directly from raw touches.
    private let fieldView = TouchFieldView()

    override init(frame: CGRect) {
        super.init(frame: frame)
        isMultipleTouchEnabled = true
        backgroundColor = .clear
        fieldView.frame = bounds
        fieldView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        addSubview(fieldView)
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
        let active = activeTouches(event)

        if !gestureActive {
            // Brand-new gesture: reset accumulators.
            gestureActive = true
            onContact?(true)
            startFrameLink()
            startTime = now()
            maxTouchCount = 0
            totalMovement = 0
            engagedMultiFinger = false
            didSendScroll = false
            engagedThreeFinger = false
            swipeFired = false
            slop = .zero
            brokeAway = false
            // Fingers on the glass: the Mac stops any coasting scroll.
            send?(.touchDown)

            // Tap-and-a-half: a fresh single touch right after a tap.
            dragArmed = active.count == 1 && now() - lastTapEndTime < tapDragWindow
        }

        if active.count >= 2 {
            engagedMultiFinger = true
            dragArmed = false   // a second finger: this is a scroll, not a drag
        }
        if active.count >= 3 && !engagedThreeFinger {
            engagedThreeFinger = true
            swipeTravel = .zero
            if didSendScroll {
                didSendScroll = false
                send?(.scrollEnd(t: stamp(event)))
            }
        }
        maxTouchCount = max(maxTouchCount, active.count)
        lastSingle = active.first?.location(in: self) ?? .zero
        lastCentroid = centroid(of: active)
        fieldView.ingest(touches: active, at: event?.timestamp ?? now())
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
                didSendScroll = true
                send?(.scroll(dx: Float(dx), dy: Float(dy), t: stamp(event)))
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
                var dx = p.x - lastSingle.x
                var dy = p.y - lastSingle.y
                lastSingle = p
                totalMovement += abs(dx) + abs(dy)
                if !brokeAway {
                    slop.dx += dx; slop.dy += dy
                    guard (slop.dx * slop.dx + slop.dy * slop.dy).squareRoot() > breakaway else { continue }
                    brokeAway = true
                    dx = slop.dx; dy = slop.dy
                    if dragArmed {
                        dragArmed = false
                        isDragging = true
                        send?(.mouseDown(.left))
                        Haptics.click()
                    }
                }
                if dx != 0 || dy != 0 {
                    send?(.move(dx: Float(dx), dy: Float(dy), t: GlideClock.stamp(sample.timestamp)))
                }
            }
        }
        flush?()
        fieldView.ingest(touches: active, at: event?.timestamp ?? now())
    }

    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) {
        let remaining = activeTouches(event)
        fieldView.ingest(touches: remaining, at: event?.timestamp ?? now())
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
                // Also the second (or third) tap of a double tap: the Mac
                // counts clicks, so it arrives as a double-click.
                send?(.click(.left))
                Haptics.tap()
                lastTapEndTime = now()   // arm the tap-and-a-half window
            }
        }
        if didSendScroll {
            // Fingers off the glass: the Mac ends the scroll and coasts if it
            // was a fling.
            send?(.scrollEnd(t: stamp(event)))
        }
        endGesture()
    }

    private func endGesture() {
        onContact?(false)
        stopFrameLink()
        gestureActive = false
        dragArmed = false
        maxTouchCount = 0
        engagedMultiFinger = false
        didSendScroll = false
        engagedThreeFinger = false
    }

    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) {
        if isDragging {
            send?(.mouseUp(.left))
            isDragging = false
        }
        if didSendScroll {
            send?(.scrollEnd(t: stamp(event)))
        }
        fieldView.cancelTouches(at: event?.timestamp ?? now())
        endGesture()
    }

    // MARK: - Frame rate

    private func startFrameLink() {
        guard frameLink == nil else { return }
        let link = CADisplayLink(target: self, selector: #selector(frame(_:)))
        link.preferredFrameRateRange = CAFrameRateRange(minimum: 80, maximum: 120, preferred: 120)
        link.add(to: .main, forMode: .common)
        frameLink = link
    }

    @objc private func frame(_ link: CADisplayLink) {}

    private func stopFrameLink() {
        frameLink?.invalidate()
        frameLink = nil
    }

    override func willMove(toWindow newWindow: UIWindow?) {
        super.willMove(toWindow: newWindow)
        if newWindow == nil { stopFrameLink() }
    }

    #if DEBUG
    private var reel: DemoReel?

    override func didMoveToWindow() {
        super.didMoveToWindow()
        reel?.stop()
        reel = nil
        guard LaunchFlags.reel, window != nil else { return }
        reel = DemoReel(field: fieldView, send: { [weak self] in self?.send?($0) },
                        contact: { [weak self] in self?.onContact?($0) },
                        onLoop: { DemoReel.reset?() })
    }
    #endif
}
