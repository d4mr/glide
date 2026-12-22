//
//  DiscoveryView.swift
//  Glide (iOS remote)
//
//  The pairing screen. Hosts appear automatically over Bonjour — the user
//  taps the Mac they want and enters the 6-digit pairing code shown on it.
//

import SwiftUI

struct DiscoveryView: View {
    @EnvironmentObject private var client: TouchpadClient
    @State private var pairingHost: GlideHost?
    @State private var showingAbout = false

    var body: some View {
        VStack(spacing: 0) {
            hero
            Spacer(minLength: 8)
            hostList
            Spacer()
            footer
        }
        .padding(.horizontal, 22)
        .onAppear { client.startBrowsing() }
        .sheet(isPresented: $showingAbout) {
            AboutView()
                .presentationBackground(Glide.background)
        }
        .sheet(item: $pairingHost) { host in
            PairingSheet(host: host, initialCode: client.rememberedPasscode(for: host))
                .environmentObject(client)
                .presentationDetents([.height(360)])
                .presentationBackground(Glide.background)
        }
    }

    // MARK: Hero

    private var hero: some View {
        HStack(spacing: 10) {
            Image("Glider")
                .resizable()
                .frame(width: 37, height: 37)
                .accessibilityHidden(true)
            Text("Glide")
                .font(.system(size: 29, weight: .semibold, design: .rounded))
        }
        .padding(.top, 28)
    }

    // MARK: Host list

    @ViewBuilder
    private var hostList: some View {
        if client.hosts.isEmpty {
            searching
        } else {
            VStack(spacing: 12) {
                HStack {
                    Text("NEARBY MACS")
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(.white.opacity(0.62))
                        .tracking(1.5)
                    Spacer()
                    if client.isScanning { miniSpinner }
                }
                ForEach(client.hosts) { host in
                    HostRow(host: host) { pairingHost = host }
                }
            }
        }
    }

    @ViewBuilder
    private var searching: some View {
        if let problem = client.browseProblem {
            VStack(spacing: 14) {
                Image(systemName: "wifi.exclamationmark")
                    .font(.system(size: 34))
                    .foregroundStyle(Glide.accent)
                Text(problem)
                    .font(.callout)
                    .multilineTextAlignment(.center)
                    .foregroundStyle(.white.opacity(0.8))
                Button("Open Settings") {
                    if let url = URL(string: UIApplication.openSettingsURLString) {
                        UIApplication.shared.open(url)
                    }
                }
                .buttonStyle(.borderedProminent)
                .tint(Glide.blue)
            }
            .frame(maxWidth: .infinity)
            .padding(.vertical, 40)
            .padding(.horizontal, 20)
        } else {
            radar
        }
    }

    private var radar: some View {
        VStack(spacing: 12) {
            SearchField()
                .frame(maxWidth: 320, minHeight: 110, idealHeight: 286, maxHeight: 300)
                .allowsHitTesting(false)
                .accessibilityHidden(true)
            Text("Looking for your Mac…")
                .font(.title3.weight(.semibold))
            Text("Open Glide on your Mac. Not on the same Wi-Fi? Leave Wi-Fi on here and click Glide in the Mac’s menu bar.")
                .font(.subheadline)
                .multilineTextAlignment(.center)
                .foregroundStyle(.secondary)
                .frame(maxWidth: 270)
            ShareLink(item: GlideLinks.site) {
                Label("Send Glide to your Mac", systemImage: "square.and.arrow.up")
            }
            .font(.subheadline.weight(.semibold))
            .buttonStyle(.bordered)
            .buttonBorderShape(.capsule)
            .padding(.top, 8)
        }
        .frame(maxWidth: .infinity)
        .padding(.bottom, 42)
    }

    private var miniSpinner: some View {
        ProgressView().controlSize(.small).tint(Glide.accent)
    }

    // MARK: Footer

    @ViewBuilder
    private var footer: some View {
        if case let .failed(message) = client.connection {
            Text(message)
                .font(.caption)
                .foregroundStyle(.red.opacity(0.8))
                .padding(.bottom, 20)
        } else if case let .connecting(name) = client.connection {
            Label("Connecting to \(name)…", systemImage: "antenna.radiowaves.left.and.right")
                .font(.caption)
                .foregroundStyle(.white.opacity(0.6))
                .padding(.bottom, 20)
        } else {
            HStack(spacing: 24) {
                Button("Try the demo") {
                    Haptics.select()
                    client.startDemo()
                }
                .foregroundStyle(Glide.accent)
                Button("About & privacy") { showingAbout = true }
                    .foregroundStyle(.white.opacity(0.7))
            }
            .font(.footnote.weight(.medium))
            .frame(minHeight: 44)
            .padding(.bottom, 8)
        }
    }
}

// MARK: - Host row

private struct HostRow: View {
    let host: GlideHost
    let action: () -> Void

    var body: some View {
        Button {
            Haptics.select()
            action()
        } label: {
            HStack(spacing: 14) {
                Image(systemName: "macbook")
                    .font(.system(size: 22))
                    .foregroundStyle(Glide.accent)
                    .frame(width: 38)
                VStack(alignment: .leading, spacing: 2) {
                    Text(host.name)
                        .font(.body.weight(.semibold))
                        .foregroundStyle(.white)
                    Text(host.nearby ? "Direct connection" : "Ready to connect")
                        .font(.caption)
                        .foregroundStyle(.white.opacity(0.5))
                }
                Spacer()
                Image(systemName: "chevron.right")
                    .font(.footnote.weight(.bold))
                    .foregroundStyle(.white.opacity(0.3))
            }
            .padding(16)
            .glassCard()
        }
        .buttonStyle(PressableStyle())
    }
}

// MARK: - Pairing sheet

private struct PairingSheet: View {
    @EnvironmentObject private var client: TouchpadClient
    let host: GlideHost

    @State private var code: String
    @FocusState private var focused: Bool

    init(host: GlideHost, initialCode: String) {
        self.host = host
        _code = State(initialValue: initialCode)
    }

    private var connecting: Bool {
        if case .connecting = client.connection { return true }
        return false
    }
    private var failed: Bool {
        if case .failed = client.connection { return true }
        return false
    }

    var body: some View {
        VStack(spacing: 20) {
            Capsule().fill(.white.opacity(0.15))
                .frame(width: 38, height: 5)
                .padding(.top, 10)

            VStack(spacing: 12) {
                Image(systemName: "lock.fill")
                    .font(.system(size: 23, weight: .semibold))
                    .foregroundStyle(Glide.accent)
                    .frame(height: 56)
                Text("Pair with \(host.name)")
                    .font(.headline).foregroundStyle(.white)
                Text("Enter the 6-digit code shown in Glide on your Mac.")
                    .font(.subheadline)
                    .foregroundStyle(.white.opacity(0.55))
                    .multilineTextAlignment(.center)
            }

            ZStack {
                if code.isEmpty {
                    Text("------")
                        .font(.system(size: 32, weight: .semibold, design: .rounded))
                        .tracking(12)
                        .foregroundStyle(.white.opacity(0.18))
                        .allowsHitTesting(false)
                }
                TextField("", text: $code)
                    .keyboardType(.numberPad)
                    .focused($focused)
                    .multilineTextAlignment(.center)
                    .font(.system(size: 32, weight: .semibold, design: .rounded))
                    .monospacedDigit()
                    .tracking(12)
                    .foregroundStyle(.white)
                    .tint(Glide.accent)
                    .onChange(of: code) { _, value in
                        code = String(value.filter(\.isNumber).prefix(6))
                        if code.count == 6 { submit() }
                    }
            }
            .padding(.vertical, 14)
            .frame(maxWidth: .infinity)
            .glassCard(cornerRadius: 18)

            if failed {
                Label("Couldn’t connect. Check the code.", systemImage: "exclamationmark.triangle.fill")
                    .font(.caption)
                    .foregroundStyle(Glide.accent)
            }

            Button(action: submit) {
                Group {
                    if connecting { ProgressView().tint(.white) }
                    else { Text("Connect").font(.body.weight(.semibold)) }
                }
                .frame(maxWidth: .infinity).frame(height: 52)
                .foregroundStyle(.white)
                .background(code.count == 6 ? AnyShapeStyle(Glide.accentGradient)
                                            : AnyShapeStyle(Glide.surface),
                            in: RoundedRectangle(cornerRadius: 16, style: .continuous))
            }
            .buttonStyle(PressableStyle())
            .disabled(code.count != 6 || connecting)

            Spacer(minLength: 0)
        }
        .padding(.horizontal, 24)
        .task {
            try? await Task.sleep(for: .milliseconds(350))
            if !connecting { focused = true }
        }
    }

    private func submit() {
        guard code.count == 6, !connecting else { return }
        Haptics.select()
        focused = false
        client.connect(to: host, passcode: code)
    }
}

// MARK: - Decorative

/// A button style with a satisfying press-down scale.
struct PressableStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
            .opacity(configuration.isPressed ? 0.85 : 1)
            .animation(.spring(response: 0.3, dampingFraction: 0.6), value: configuration.isPressed)
    }
}
