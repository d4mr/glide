//
//  GlideRemoteApp.swift
//  Glide (iOS remote)
//

import SwiftUI

@main
struct GlideRemoteApp: App {
    @StateObject private var client = TouchpadClient()

    init() { Haptics.prepare() }

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(client)
                .preferredColorScheme(.dark)
                .tint(Glide.accent)
        }
    }
}

/// Switches between the discovery screen and the live trackpad depending on
/// whether we're connected to a host.
struct RootView: View {
    @EnvironmentObject private var client: TouchpadClient
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        ZStack {
            Glide.background.ignoresSafeArea()

            if client.isConnected {
                ConnectedView()
                    .transition(.move(edge: .bottom).combined(with: .opacity))
            } else {
                DiscoveryView()
                    .transition(.opacity)
            }
        }
        .animation(.spring(response: 0.45, dampingFraction: 0.85), value: client.isConnected)
        .onChange(of: scenePhase, initial: true) { _, phase in
            // Back in front: pick the last Mac up again.
            if phase == .active { client.resume() }
        }
        #if DEBUG
        .onAppear {
            DemoReel.reset = { client.demo.reset() }
            if LaunchFlags.demo { client.startDemo() }
        }
        #endif
        .onChange(of: client.isConnected, initial: true) { _, connected in
            // A trackpad shouldn't dim and lock mid-use.
            UIApplication.shared.isIdleTimerDisabled = connected
        }
    }
}
