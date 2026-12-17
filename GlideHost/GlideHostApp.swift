//
//  GlideHostApp.swift
//  Glide (macOS host)
//
//  A menu-bar-only utility. No dock icon, no main window — just a status item
//  whose popover shows pairing state and a couple of preferences.
//

import SwiftUI

@main
struct GlideHostApp: App {
    @StateObject private var server: TouchpadServer
    @StateObject private var permissions: PermissionsManager

    init() {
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
