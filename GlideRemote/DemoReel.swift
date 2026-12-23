//
//  DemoReel.swift
//  Glide (iOS remote)
//
//  Debug builds only: plays a scripted set of gestures on the trackpad so
//  screenshots and clips can be captured from the simulator.
//
//      xcrun simctl launch booted com.d4mr.glide -demo -reel
//      … -demo -mode remote
//      … add -connected to leave out the pretend Mac
//

#if DEBUG
import UIKit

enum LaunchFlags {
    static let arguments = ProcessInfo.processInfo.arguments
    static let demo = arguments.contains("-demo")
    static let reel = arguments.contains("-reel")
    /// List made-up Macs instead of whatever is on this network.
    static let sampleHosts = arguments.contains("-sample-hosts")
    /// The demo, looking like a connected Mac: no pretend desktop.
    static let connected = arguments.contains("-connected")
    static let remote = arguments.contains("remote")
}

@MainActor
final class DemoReel {
    static let length: TimeInterval = 15
    /// Puts the demo Mac back to its opening state at the top of each loop.
    static var reset: (() -> Void)?

    private struct Stroke {
        enum Kind { case move, drag, scroll, swipe(GlideSpecialKey), tap }
        let kind: Kind
        let start, duration: TimeInterval
        let fingers: Int
        let path: (Double) -> CGPoint   // eased 0…1 → fraction of the pad
    }

    private static func line(_ a: CGPoint, _ b: CGPoint, bend: Double = 0) -> (Double) -> CGPoint {
        { t in
            let arc = sin(t * .pi) * bend
            return CGPoint(x: a.x + (b.x - a.x) * t + arc, y: a.y + (b.y - a.y) * t + arc * 0.4)
        }
    }

    private let strokes: [Stroke] = [
        Stroke(kind: .move, start: 0.3, duration: 1.7, fingers: 1,
               path: line(CGPoint(x: 0.7, y: 0.42), CGPoint(x: 0.35, y: 0.42), bend: -0.1)),
        Stroke(kind: .tap, start: 2.25, duration: 0.09, fingers: 1, path: { _ in CGPoint(x: 0.36, y: 0.5) }),
        Stroke(kind: .scroll, start: 3.0, duration: 1.1, fingers: 2,
               path: line(CGPoint(x: 0.5, y: 0.78), CGPoint(x: 0.5, y: 0.34), bend: 0.05)),
        Stroke(kind: .scroll, start: 4.4, duration: 1.1, fingers: 2,
               path: line(CGPoint(x: 0.5, y: 0.34), CGPoint(x: 0.5, y: 0.78), bend: -0.05)),
        Stroke(kind: .tap, start: 5.9, duration: 0.09, fingers: 1, path: { _ in CGPoint(x: 0.4, y: 0.5) }),
        Stroke(kind: .drag, start: 6.12, duration: 1.8, fingers: 1,
               path: line(CGPoint(x: 0.4, y: 0.5), CGPoint(x: 0.62, y: 0.5), bend: 0.1)),
        Stroke(kind: .swipe(.right), start: 8.6, duration: 0.6, fingers: 3,
               path: line(CGPoint(x: 0.72, y: 0.5), CGPoint(x: 0.36, y: 0.48))),
        Stroke(kind: .swipe(.left), start: 10.2, duration: 0.6, fingers: 3,
               path: line(CGPoint(x: 0.34, y: 0.5), CGPoint(x: 0.7, y: 0.48))),
        Stroke(kind: .swipe(.up), start: 11.7, duration: 0.6, fingers: 3,
               path: line(CGPoint(x: 0.5, y: 0.7), CGPoint(x: 0.5, y: 0.36))),
        Stroke(kind: .tap, start: 13.3, duration: 0.09, fingers: 1, path: { _ in CGPoint(x: 0.5, y: 0.5) }),
    ]

    private weak var field: TouchFieldView?
    private let send: (GlideMessage) -> Void
    private let onLoop: () -> Void
    private let contact: (Bool) -> Void
    private var link: CADisplayLink?
    private let origin = ProcessInfo.processInfo.systemUptime
    private var current: Int?
    private var last = CGPoint.zero
    private var fired = false

    init(field: TouchFieldView, send: @escaping (GlideMessage) -> Void, contact: @escaping (Bool) -> Void,
         onLoop: @escaping () -> Void) {
        self.onLoop = onLoop
        self.field = field
        self.send = send
        self.contact = contact
        let link = CADisplayLink(target: self, selector: #selector(frame))
        link.add(to: .main, forMode: .common)
        self.link = link
    }

    func stop() { link?.invalidate(); link = nil }

    @objc private func frame() {
        guard let field else { return stop() }
        let now = ProcessInfo.processInfo.systemUptime
        let time = (now - origin).truncatingRemainder(dividingBy: Self.length)
        let index = strokes.firstIndex { time >= $0.start && time < $0.start + $0.duration }

        if index != current {
            if let current { end(strokes[current]) }
            current = index
            if index == 0 { onLoop() }
            if let index { begin(strokes[index]) }
        }
        guard let index else {
            field.ingest(scripted: [], at: now)
            return
        }

        let stroke = strokes[index]
        let t = (time - stroke.start) / stroke.duration
        let p = stroke.path(t * t * (3 - 2 * t))
        field.ingest(scripted: (0..<stroke.fingers).map { i in
            let spread = Double(i) - Double(stroke.fingers - 1) / 2
            // Middle finger leads, like a hand would.
            return (index * 10 + i, p.x + spread * 0.2, p.y + abs(spread) * 0.05 + spread * 0.02)
        }, at: now)

        let dx = Float((p.x - last.x) * field.bounds.width), dy = Float((p.y - last.y) * field.bounds.height)
        last = p
        let scale = Float(400 / max(field.bounds.width, 1))   // same pointer travel on iPad
        switch stroke.kind {
        case .move, .drag: send(.move(dx: dx * scale, dy: dy * scale, t: 0))
        case .scroll: send(.scroll(dx: dx, dy: dy * 0.8 * scale, t: 0))
        case let .swipe(key):
            if t > 0.45, !fired { fired = true; send(.key(key, .control)) }
        case .tap: break
        }
    }

    private func begin(_ stroke: Stroke) {
        contact(true)
        last = stroke.path(0)
        fired = false
        if case .drag = stroke.kind { send(.mouseDown(.left)) }
    }

    private func end(_ stroke: Stroke) {
        contact(false)
        switch stroke.kind {
        case .tap: send(.click(.left))
        case .drag: send(.mouseUp(.left))
        default: break
        }
    }
}
#endif
