//
//  DiscoveryView.swift
//  Glide (iOS remote)
//
//  The pairing screen. Hosts appear automatically over Bonjour — the user
//  just taps the Mac they want. No codes, no IP addresses, no setup.
//

import SwiftUI

struct DiscoveryView: View {
    @EnvironmentObject private var client: TouchpadClient
    @State private var pairingHost: GlideHost?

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
        .sheet(item: $pairingHost) { host in
            PairingSheet(host: host)
                .environmentObject(client)
                .presentationDetents([.height(360)])
                .presentationBackground(Glide.background)
        }
    }

    // MARK: Hero

    private var hero: some View {
        VStack(spacing: 18) {
            ZStack {
                Circle()
                    .fill(Glide.accentGradient)
                    .frame(width: 96, height: 96)
                    .blur(radius: 18)
                    .opacity(0.6)
                Image(systemName: "rectangle.and.hand.point.up.left.fill")
                    .font(.system(size: 40, weight: .semibold))
                    .foregroundStyle(.white)
            }
            VStack(spacing: 6) {
                Text("Glide")
                    .font(.system(size: 34, weight: .bold, design: .rounded))
                    .foregroundStyle(.white)
                Text("Your iPhone, now a trackpad.")
                    .font(.subheadline)
                    .foregroundStyle(.white.opacity(0.6))
            }
        }
        .padding(.top, 60)
        .padding(.bottom, 36)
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
                        .foregroundStyle(.white.opacity(0.4))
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
                .tint(Glide.accent)
            }
            .frame(maxWidth: .infinity)
            .padding(.vertical, 40)
            .padding(.horizontal, 20)
        } else {
            radar
        }
    }

    private var radar: some View {
        VStack(spacing: 16) {
            PulsingRadar()
            Text("Looking for your Mac…")
                .font(.callout)
                .foregroundStyle(.white.opacity(0.7))
            Text("Open Glide on your Mac and keep both devices on the same Wi-Fi.")
                .font(.caption)
                .multilineTextAlignment(.center)
                .foregroundStyle(.white.opacity(0.4))
                .padding(.horizontal, 30)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 40)
    }

    private var miniSpinner: some View {
        ProgressView().controlSize(.small).tint(.white.opacity(0.5))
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
            Text("Open source · MIT")
                .font(.caption2)
                .foregroundStyle(.white.opacity(0.25))
                .padding(.bottom, 20)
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
                    .foregroundStyle(.white)
                    .frame(width: 38)
                VStack(alignment: .leading, spacing: 2) {
                    Text(host.name)
                        .font(.body.weight(.semibold))
                        .foregroundStyle(.white)
                    Text("Ready to connect")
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

    @State private var code = ""
    @FocusState private var focused: Bool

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
                ZStack {
                    Circle().fill(Glide.accentGradient)
                        .frame(width: 60, height: 60).blur(radius: 14).opacity(0.55)
                    Image(systemName: "lock.fill")
                        .font(.system(size: 24, weight: .semibold))
                        .foregroundStyle(.white)
                }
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
        .onAppear {
            code = client.rememberedPasscode
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.35) { focused = true }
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

/// Three expanding rings to signal active scanning.
private struct PulsingRadar: View {
    @State private var animate = false
    var body: some View {
        ZStack {
            ForEach(0..<3) { i in
                Circle()
                    .stroke(Glide.accent.opacity(0.5), lineWidth: 2)
                    .frame(width: 40, height: 40)
                    .scaleEffect(animate ? 2.4 : 0.8)
                    .opacity(animate ? 0 : 0.8)
                    .animation(.easeOut(duration: 2).repeatForever(autoreverses: false)
                        .delay(Double(i) * 0.6), value: animate)
            }
            Image(systemName: "dot.radiowaves.left.and.right")
                .font(.title2)
                .foregroundStyle(.white)
        }
        .frame(height: 100)
        .onAppear { animate = true }
    }
}

/// A button style with a satisfying press-down scale.
struct PressableStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
            .opacity(configuration.isPressed ? 0.85 : 1)
            .animation(.spring(response: 0.3, dampingFraction: 0.6), value: configuration.isPressed)
    }
}
