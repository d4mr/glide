//
//  Permissions.swift
//  Glide (macOS host)
//
//  Watches the Accessibility permission that CGEvent posting requires and
//  exposes it to SwiftUI. Local-network permission is requested implicitly by
//  the first Bonjour listener and doesn't have a queryable status API, so it's
//  surfaced through the connection state instead.
//

import ApplicationServices
import AppKit
import Combine

@MainActor
final class PermissionsManager: ObservableObject {
    /// True once the user has granted Accessibility access to Glide.
    @Published private(set) var accessibilityTrusted = false {
        didSet { if accessibilityTrusted != oldValue { onTrustChange?(accessibilityTrusted) } }
    }
    var onTrustChange: ((Bool) -> Void)?

    private var timer: Timer?

    init() {
        refresh()
        // The system gives no callback when the toggle flips, so poll gently.
        timer = Timer.scheduledTimer(withTimeInterval: 1.0, repeats: true) { [weak self] _ in
            Task { @MainActor in self?.refresh() }
        }
    }

    deinit { timer?.invalidate() }

    func refresh() {
        // Only the right to post input events, not full Accessibility (which
        // would also let Glide read other apps' windows). Glide never reads.
        // CGPreflightPostEventAccess can stay false for the life of the
        // process after a grant made in System Settings' Accessibility list
        // (seen on macOS 27); AXIsProcessTrusted follows that switch live,
        // and Accessibility covers posting events.
        accessibilityTrusted = CGPreflightPostEventAccess() || AXIsProcessTrusted()
    }

    /// Shows the system prompt (only appears the first time) and refreshes.
    func requestAccessibility() {
        _ = CGRequestPostEventAccess()
        refresh()
    }

    /// Deep-links straight to the Accessibility pane in System Settings.
    func openAccessibilitySettings() {
        let url = URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")!
        NSWorkspace.shared.open(url)
    }
}
