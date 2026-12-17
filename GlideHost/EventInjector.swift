//
//  EventInjector.swift
//  Glide (macOS host)
//
//  Translates GlideMessages into real system events using CoreGraphics.
//  Posting these events requires the Accessibility permission (handled by
//  `PermissionsManager`) and the app must not be sandboxed.
//

import CoreGraphics
import AppKit

/// Turns incoming remote events into actual pointer / keyboard activity.
/// Everything funnels through `apply(_:)` on the server's network queue, so
/// the control and motion channels inject in one order.
final class EventInjector: @unchecked Sendable {

    /// Scroll-wheel speed multiplier.
    var scrollSpeed: Double = 1.0
    /// Natural ("reverse") scrolling, matching the macOS default.
    var naturalScrolling: Bool = true

    /// Tracks whether the left button is currently held so moves become drags.
    private var leftButtonDown = false

    /// Where we last put the cursor, with its fractional part. Reading the
    /// position back from the system each time would round away sub-point
    /// motion, which makes slow movement stutter.
    private var cursor: CGPoint?
    /// Scroll left over after rounding to whole pixels, carried forward.
    private var scrollRemainder = CGVector.zero

    /// Applies a discrete or already-timed message. Moves and scrolls arrive
    /// here pre-accelerated, from the playout tick (see MotionPlayout).
    func apply(_ message: GlideMessage) {
        switch message {
        case let .move(dx, dy, _):    moveCursor(dx: Double(dx), dy: Double(dy))
        case let .scroll(dx, dy, _):  scroll(dx: Double(dx), dy: Double(dy))
        case let .mouseDown(button):  mouseDown(button)
        case let .mouseUp(button):    mouseUp(button)
        case let .click(button):      click(button)
        case .doubleClick:            doubleClick()
        case let .text(string):       typeText(string)
        case let .key(key, mods):     press(key, modifiers: mods)
        case let .media(key):         press(media: key)
        case let .shortcut(character, mods): press(character: character, modifiers: mods)
        case .hello, .welcome, .ping, .bind: break
        }
    }

    // MARK: - Pointer

    private func systemLocation() -> CGPoint {
        // CGEvent gives us the location in the flipped (top-left origin) space
        // that mouse events expect.
        CGEvent(source: nil)?.location ?? .zero
    }

    /// Our idea of the cursor, unless something else (the real trackpad, a
    /// mouse) has moved it since; then theirs wins.
    private func currentLocation() -> CGPoint {
        let system = systemLocation()
        if let cursor, abs(cursor.x - system.x) < 1.5, abs(cursor.y - system.y) < 1.5 {
            return cursor
        }
        return system
    }

    /// Keeps the point on a real display. The union of all display rects
    /// isn't enough with displays of different sizes, so a point that falls
    /// in a gap is pulled onto the display nearest to it.
    private func clampToDisplays(_ point: CGPoint) -> CGPoint {
        var ids = [CGDirectDisplayID](repeating: 0, count: 16)
        var count: UInt32 = 0
        guard CGGetActiveDisplayList(16, &ids, &count) == .success, count > 0 else { return point }
        let rects = ids.prefix(Int(count)).map { CGDisplayBounds($0) }
        if rects.contains(where: { $0.contains(point) }) { return point }

        var best = point
        var bestDistance = Double.infinity
        for r in rects {
            let p = CGPoint(x: min(max(point.x, r.minX), r.maxX - 1),
                            y: min(max(point.y, r.minY), r.maxY - 1))
            let d = (p.x - point.x) * (p.x - point.x) + (p.y - point.y) * (p.y - point.y)
            if d < bestDistance { bestDistance = d; best = p }
        }
        return best
    }

    /// Moves by an already-accelerated delta.
    func moveCursor(dx: Double, dy: Double) {
        guard dx != 0 || dy != 0 else { return }
        let from = currentLocation()
        let target = clampToDisplays(CGPoint(x: from.x + dx, y: from.y + dy))
        cursor = target

        let type: CGEventType = leftButtonDown ? .leftMouseDragged : .mouseMoved
        let event = CGEvent(mouseEventSource: nil, mouseType: type,
                            mouseCursorPosition: target, mouseButton: .left)
        // Reporting deltas helps games / drawing apps that read them directly.
        event?.setDoubleValueField(.mouseEventDeltaX, value: target.x - from.x)
        event?.setDoubleValueField(.mouseEventDeltaY, value: target.y - from.y)
        event?.post(tap: .cghidEventTap)
    }

    func scroll(dx: Double, dy: Double) {
        let sign: Double = naturalScrolling ? 1 : -1
        let x = sign * dx * scrollSpeed + scrollRemainder.dx
        let y = sign * dy * scrollSpeed + scrollRemainder.dy
        let vx = x.rounded(.towardZero), vy = y.rounded(.towardZero)
        scrollRemainder = CGVector(dx: x - vx, dy: y - vy)
        guard vx != 0 || vy != 0 else { return }
        let event = CGEvent(scrollWheelEvent2Source: nil, units: .pixel,
                            wheelCount: 2,
                            wheel1: Int32(clamping: Int(vy)),   // vertical
                            wheel2: Int32(clamping: Int(vx)),   // horizontal
                            wheel3: 0)
        // Mark it as trackpad-style continuous scrolling.
        event?.setIntegerValueField(.scrollWheelEventIsContinuous, value: 1)
        event?.post(tap: .cghidEventTap)
    }

    // MARK: - Buttons

    private func cgButton(_ button: GlideButton) -> CGMouseButton {
        button == .left ? .left : .right
    }

    // Down / up arrive on both channels (motion for timing, control for
    // reliability), so each is applied once: a repeat is a duplicate.
    private var rightButtonDown = false

    private func mouseDown(_ button: GlideButton) {
        if button == .left {
            guard !leftButtonDown else { return }
            leftButtonDown = true
        } else {
            guard !rightButtonDown else { return }
            rightButtonDown = true
        }
        postButton(button, down: true)
    }

    private func mouseUp(_ button: GlideButton) {
        if button == .left {
            guard leftButtonDown else { return }
            leftButtonDown = false
        } else {
            guard rightButtonDown else { return }
            rightButtonDown = false
        }
        postButton(button, down: false)
    }

    private func postButton(_ button: GlideButton, down: Bool, clickCount: Int64 = 1) {
        let location = cursor.map { _ in currentLocation() } ?? systemLocation()
        let type: CGEventType
        switch (button, down) {
        case (.left, true):   type = .leftMouseDown
        case (.left, false):  type = .leftMouseUp
        case (.right, true):  type = .rightMouseDown
        case (.right, false): type = .rightMouseUp
        }
        let event = CGEvent(mouseEventSource: nil, mouseType: type,
                            mouseCursorPosition: location, mouseButton: cgButton(button))
        event?.setIntegerValueField(.mouseEventClickState, value: clickCount)
        event?.post(tap: .cghidEventTap)
    }

    private func click(_ button: GlideButton) {
        postButton(button, down: true)
        postButton(button, down: false)
    }

    private func doubleClick() {
        // First click.
        postButton(.left, down: true, clickCount: 1)
        postButton(.left, down: false, clickCount: 1)
        // Second click carries clickState 2 so apps register a double-click.
        postButton(.left, down: true, clickCount: 2)
        postButton(.left, down: false, clickCount: 2)
    }

    // MARK: - Keyboard

    private func typeText(_ string: String) {
        // Posting Unicode directly handles emoji, accents, and IME output that
        // a keycode-based path would mangle.
        for scalarChunk in string.chunkedForEvents() {
            let down = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: true)
            down?.keyboardSetUnicodeString(stringLength: scalarChunk.count, unicodeString: scalarChunk)
            down?.post(tap: .cghidEventTap)

            let up = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: false)
            up?.keyboardSetUnicodeString(stringLength: scalarChunk.count, unicodeString: scalarChunk)
            up?.post(tap: .cghidEventTap)
        }
    }

    private func press(_ key: GlideSpecialKey, modifiers: GlideModifiers) {
        let keyCode = Self.keyCode(for: key)
        var flags = Self.flags(modifiers)
        // A real keyboard tags arrows (and forward delete) as fn / keypad
        // keys; system shortcuts such as ⌃→ for Spaces only match with them.
        switch key {
        case .left, .right, .up, .down: flags.formUnion([.maskSecondaryFn, .maskNumericPad])
        case .forwardDelete:            flags.insert(.maskSecondaryFn)
        default: break
        }
        postKey(keyCode, flags: flags)
    }

    private static func flags(_ modifiers: GlideModifiers) -> CGEventFlags {
        var flags: CGEventFlags = []
        if modifiers.contains(.command) { flags.insert(.maskCommand) }
        if modifiers.contains(.shift)   { flags.insert(.maskShift) }
        if modifiers.contains(.option)  { flags.insert(.maskAlternate) }
        if modifiers.contains(.control) { flags.insert(.maskControl) }
        return flags
    }

    /// A shortcut: the character's physical key with modifiers held. Uses the
    /// ANSI positions, which is what macOS matches shortcuts against.
    private func press(character: String, modifiers: GlideModifiers) {
        guard let first = character.first else { return }
        var flags = Self.flags(modifiers)
        let lower = Character(first.lowercased())
        if first.isUppercase { flags.insert(.maskShift) }
        if let code = Self.ansiKeyCodes[lower] {
            postKey(code, flags: flags)
        } else if modifiers.isEmpty || modifiers == .shift {
            typeText(character)
        } else {
            // No physical key for it: best effort, the character with flags.
            postKey(0, flags: flags, unicode: Array(character.utf16))
        }
    }

    private func postKey(_ keyCode: CGKeyCode, flags: CGEventFlags, unicode: [UniChar]? = nil) {
        let down = CGEvent(keyboardEventSource: nil, virtualKey: keyCode, keyDown: true)
        down?.flags = flags
        if let unicode { down?.keyboardSetUnicodeString(stringLength: unicode.count, unicodeString: unicode) }
        down?.post(tap: .cghidEventTap)

        let up = CGEvent(keyboardEventSource: nil, virtualKey: keyCode, keyDown: false)
        up?.flags = flags
        if let unicode { up?.keyboardSetUnicodeString(stringLength: unicode.count, unicodeString: unicode) }
        up?.post(tap: .cghidEventTap)
    }

    // MARK: - Media keys

    private func press(media key: GlideMediaKey) {
        // CoreGraphics has no media-key API, so we post the same NSSystemDefined
        // events the physical function-row keys generate.
        let nxKeyType: Int32
        switch key {
        case .playPause:     nxKeyType = 16  // NX_KEYTYPE_PLAY
        case .nextTrack:     nxKeyType = 17  // NX_KEYTYPE_NEXT
        case .previousTrack: nxKeyType = 18  // NX_KEYTYPE_PREVIOUS
        case .fastForward:   nxKeyType = 19  // NX_KEYTYPE_FAST
        case .rewind:        nxKeyType = 20  // NX_KEYTYPE_REWIND
        case .volumeUp:      nxKeyType = 0   // NX_KEYTYPE_SOUND_UP
        case .volumeDown:    nxKeyType = 1   // NX_KEYTYPE_SOUND_DOWN
        case .mute:          nxKeyType = 7   // NX_KEYTYPE_MUTE
        }
        postSystemDefined(nxKeyType, down: true)
        postSystemDefined(nxKeyType, down: false)
    }

    private func postSystemDefined(_ keyType: Int32, down: Bool) {
        let state: Int32 = down ? 0xA : 0xB
        let data1 = Int((keyType << 16) | (state << 8))
        let flags = NSEvent.ModifierFlags(rawValue: down ? 0xA00 : 0xB00)
        guard let event = NSEvent.otherEvent(with: .systemDefined,
                                             location: .zero,
                                             modifierFlags: flags,
                                             timestamp: 0,
                                             windowNumber: 0,
                                             context: nil,
                                             subtype: 8,
                                             data1: data1,
                                             data2: -1) else { return }
        event.cgEvent?.post(tap: .cghidEventTap)
    }

    /// US-ANSI virtual keycodes for every character on the main key block.
    private static let ansiKeyCodes: [Character: CGKeyCode] = [
        "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
        "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17,
        "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25, "7": 26,
        "-": 27, "8": 28, "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35,
        "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44,
        "n": 45, "m": 46, ".": 47, "`": 50, " ": 49, "\t": 48,
    ]

    /// Maps our portable special keys to macOS virtual keycodes.
    private static func keyCode(for key: GlideSpecialKey) -> CGKeyCode {
        switch key {
        case .return:        return 36
        case .delete:        return 51   // backspace
        case .tab:           return 48
        case .escape:        return 53
        case .left:          return 123
        case .right:         return 124
        case .up:            return 126
        case .down:          return 125
        case .space:         return 49
        case .forwardDelete: return 117
        }
    }
}

private extension String {
    /// CGEvent's Unicode string API works best on short chunks; split on
    /// grapheme boundaries so multi-scalar emoji stay intact.
    func chunkedForEvents() -> [[UniChar]] {
        map { Array(String($0).utf16) }
    }
}
