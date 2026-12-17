//
//  GlideHostApp.swift
//  Glide (macOS host)
//
//  A menu-bar-only utility. No dock icon, no main window — just a status item
//  whose popover shows pairing state and a couple of preferences.
//

import SwiftUI
import Sparkle

@main
struct GlideHostApp: App {
    @StateObject private var server: TouchpadServer
    @StateObject private var permissions: PermissionsManager
    @StateObject private var updates = UpdateChecker()

    init() {
        // A permission probe launched by PermissionsManager: answer and exit
        // before any UI or networking starts.
        if CommandLine.arguments.contains(PermissionsManager.checkFlag) {
            exit(PermissionsManager.inProcessAccess() ? 0 : 1)
        }
        let server = TouchpadServer()
        let permissions = PermissionsManager()
        // Advertise from launch (so launch-at-login just works), not from the
        // first time someone opens the menu.
        permissions.onTrustChange = { trusted in
            if trusted { server.start() }
        }
        if permissions.accessibilityTrusted { server.start() }
        _server = StateObject(wrappedValue: server)
        _permissions = StateObject(wrappedValue: permissions)
    }

    var body: some Scene {
        MenuBarExtra {
            HostPanel()
                .environmentObject(server)
                .environmentObject(permissions)
                .environmentObject(updates)
        } label: {
            Image(systemName: menuBarSymbol)
                .accessibilityLabel("Glide")
        }
        .menuBarExtraStyle(.window)
    }

    /// The glyph subtly reflects connection state at a glance.
    private var menuBarSymbol: String {
        server.remotes.isEmpty ? "rectangle.and.hand.point.up.left"
                               : "rectangle.and.hand.point.up.left.fill"
    }
}

/// Sparkle 2 self-updates from GitHub Releases. The feed and the public
/// EdDSA key are in Info.plist (SUFeedURL, SUPublicEDKey); updates are
/// checked daily and installed in the background.
@MainActor
final class UpdateChecker: ObservableObject {
    private let controller = SPUStandardUpdaterController(startingUpdater: true,
                                                          updaterDelegate: nil,
                                                          userDriverDelegate: nil)
    @Published private(set) var canCheck = false

    init() {
        controller.updater.publisher(for: \.canCheckForUpdates).assign(to: &$canCheck)
    }

    func check() {
        // The menu-bar panel is an accessory app: bring Sparkle's window forward.
        NSApp.activate(ignoringOtherApps: true)
        controller.checkForUpdates(nil)
    }
}
