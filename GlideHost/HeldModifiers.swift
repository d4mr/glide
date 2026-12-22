//
//  HeldModifiers.swift
//  Glide (macOS host)
//

import CoreGraphics

/// The modifiers a click should carry: only keys that are physically down.
///
/// An event made without a source starts with the system's current flags, and
/// those can still hold a modifier from a shortcut Glide posted (⌃→ for a
/// three-finger swipe). A left click that picks up a stale ⌃ is a right click.
/// Glide's shortcuts only set flags and never press a modifier key, so asking
/// for the keys themselves leaves them out, while ⌘-click with a hand on the
/// Mac's keyboard still works.
enum HeldModifiers {
    private static let keys: [(codes: [CGKeyCode], flag: CGEventFlags)] = [
        ([55, 54], .maskCommand),
        ([56, 60], .maskShift),
        ([58, 61], .maskAlternate),
        ([59, 62], .maskControl),
        ([63], .maskSecondaryFn),
    ]

    static func flags(isDown: (CGKeyCode) -> Bool = {
        CGEventSource.keyState(.hidSystemState, key: $0)
    }) -> CGEventFlags {
        var flags: CGEventFlags = []
        for key in keys where key.codes.contains(where: isDown) { flags.insert(key.flag) }
        return flags
    }
}
