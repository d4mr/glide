//
//  Haptics.swift
//  Glide (iOS remote)
//
//  Centralized, pre-prepared haptic feedback so taps feel instant and tactile.
//

import UIKit

@MainActor
enum Haptics {
    private static let light = UIImpactFeedbackGenerator(style: .light)
    private static let medium = UIImpactFeedbackGenerator(style: .medium)
    private static let rigid = UIImpactFeedbackGenerator(style: .rigid)
    private static let selection = UISelectionFeedbackGenerator()
    private static let notice = UINotificationFeedbackGenerator()

    /// Warm the engine so the first tap has zero latency.
    static func prepare() {
        light.prepare(); medium.prepare(); rigid.prepare()
    }

    static func tap()       { rigid.impactOccurred(intensity: 0.7) }
    static func click()     { medium.impactOccurred() }
    static func soft()      { light.impactOccurred(intensity: 0.5) }
    static func select()    { selection.selectionChanged() }
    static func connected() { notice.notificationOccurred(.success) }
}
