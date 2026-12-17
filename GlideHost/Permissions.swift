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

    private var pollTask: Task<Void, Never>?

    init() {
        refresh()
        // The system gives no callback when the toggle flips, so poll gently.
        pollTask = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(for: .seconds(1), tolerance: .milliseconds(200))
                guard !Task.isCancelled else { break }
                self?.refresh()
            }
        }
    }

    deinit { pollTask?.cancel() }

    /// Argument that makes a launch of Glide's own executable answer the
    /// permission question and exit (see `GlideHostApp.init`).
    nonisolated static let checkFlag = "--glide-check-input-access"

    /// What this process can do right now. Only the right to post input
    /// events is needed; an Accessibility grant also covers it.
    static func inProcessAccess() -> Bool {
        CGPreflightPostEventAccess() || AXIsProcessTrusted()
    }

    private var lastProbe = Date.distantPast
    private var relaunching = false

    func refresh() {
        if Self.inProcessAccess() { accessibilityTrusted = true; return }
        accessibilityTrusted = false
        // macOS answers this once per process (seen on macOS 27): after the
        // user grants access in System Settings, this process keeps getting
        // "no". A fresh child of Glide gets a fresh answer, attributed to
        // Glide; when it says yes, relaunch to pick the grant up.
        guard !relaunching, Date().timeIntervalSince(lastProbe) >= 2 else { return }
        lastProbe = Date()
        Task.detached(priority: .utility) {
            let granted = Self.probeFreshProcess()
            if granted { await self.relaunch() }
        }
    }

    nonisolated private static func probeFreshProcess() -> Bool {
        guard let exe = Bundle.main.executableURL else { return false }
        let p = Process()
        p.executableURL = exe
        p.arguments = [checkFlag]
        p.standardOutput = FileHandle.nullDevice
        p.standardError = FileHandle.nullDevice
        do { try p.run() } catch { return false }
        p.waitUntilExit()
        return p.terminationStatus == 0
    }

    private func relaunch() {
        guard !relaunching else { return }
        relaunching = true
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/sh")
        // The path goes in as $0, not spliced into the script.
        p.arguments = ["-c", "sleep 0.7; /usr/bin/open \"$0\"", Bundle.main.bundlePath]
        try? p.run()
        NSApplication.shared.terminate(nil)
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
