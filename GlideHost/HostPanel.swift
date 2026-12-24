//
//  HostPanel.swift
//  Glide (macOS host)
//
//  The menu-bar popover. Shows whether Glide is ready to pair, which device is
//  connected, and the one permission that matters.
//

import SwiftUI

struct HostPanel: View {
    @EnvironmentObject private var server: TouchpadServer
    @EnvironmentObject private var permissions: PermissionsManager
    @EnvironmentObject private var updates: UpdateChecker

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            header

            if !permissions.accessibilityTrusted {
                permissionCard
            } else {
                statusCard
                ForEach(server.remotes) { remote in remoteRow(remote) }
                pairingCodeCard
                preferences
            }

            Divider()
            footer
        }
        .padding(18)
        .frame(width: 300)
        .onAppear { server.menuOpened(true) }
        .onDisappear { server.menuOpened(false) }
    }

    // MARK: Header

    private var header: some View {
        HStack(spacing: 10) {
            Image("Glider")
                .resizable()
                .frame(width: 34, height: 34)
                .accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 1) {
                Text("Glide").font(.headline)
                Text(statusLine).font(.caption).foregroundStyle(.secondary)
            }
            Spacer()
            statusDot
        }
    }

    private var statusDot: some View {
        Circle()
            .fill(statusColor)
            .frame(width: 9, height: 9)
            .shadow(color: statusColor.opacity(0.7), radius: 4)
    }

    private var statusColor: Color {
        switch server.state {
        case .advertising: return server.remotes.isEmpty ? .blue : .green
        case .failed:      return .red
        case .idle:        return .secondary
        }
    }

    private var statusLine: String {
        switch server.state {
        case .idle:        return "Off"
        case .advertising:
            switch server.remotes.count {
            case 0:  return "Ready to pair"
            case 1:  return "1 device connected"
            default: return "\(server.remotes.count) devices connected"
            }
        case .failed:      return "Error"
        }
    }

    // MARK: Cards

    private var permissionCard: some View {
        VStack(alignment: .leading, spacing: 10) {
            Label("Accessibility access needed", systemImage: "lock.shield")
                .font(.subheadline.weight(.semibold))
            Text("Glide moves the pointer and types for you, which macOS gates behind Accessibility permission.")
                .font(.caption)
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
            Button {
                permissions.requestAccessibility()
                permissions.openAccessibilitySettings()
            } label: {
                Text("Grant Access…").frame(maxWidth: .infinity)
            }
            .buttonStyle(.borderedProminent)
            .controlSize(.large)
        }
        .padding(12)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
    }

    private var statusCard: some View {
        HStack(spacing: 12) {
            Image(systemName: connectionIcon)
                .font(.system(size: 22))
                .foregroundStyle(statusColor)
                .frame(width: 30)
            VStack(alignment: .leading, spacing: 2) {
                Text(connectionTitle).font(.subheadline.weight(.semibold))
                Text(connectionSubtitle).font(.caption).foregroundStyle(.secondary)
                    .fixedSize(horizontal: false, vertical: true)
            }
            Spacer()
        }
        .padding(12)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
    }

    private func remoteRow(_ remote: ConnectedRemote) -> some View {
        HStack(alignment: .top, spacing: 12) {
            Image(systemName: "iphone.gen3")
                .font(.system(size: 18))
                .foregroundStyle(.green)
                .frame(width: 30)
            VStack(alignment: .leading, spacing: 2) {
                Text(remote.name).font(.subheadline.weight(.semibold)).lineLimit(1)
                Text(remoteDetail(remote))
                    .font(.caption).foregroundStyle(.secondary)
                    .monospacedDigit()
                    .fixedSize(horizontal: false, vertical: true)
            }
            Spacer(minLength: 0)
            Button {
                server.disconnect(remote.id)
            } label: {
                Image(systemName: "xmark.circle.fill").font(.system(size: 16))
            }
            .buttonStyle(.plain)
            .foregroundStyle(.secondary)
            .help("Disconnect \(remote.name)")
        }
        .padding(12)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
    }

    private func remoteDetail(_ remote: ConnectedRemote) -> String {
        var text = remote.motionBound ? "UDP motion" : "TCP only"
        if server.smoothing, let ms = remote.smoothingMs { text += "\nSmoothing delay \(ms) ms" }
        return text
    }

    private var connectionIcon: String {
        switch server.state {
        case .advertising: return "wifi"
        case .failed:      return "exclamationmark.triangle"
        case .idle:        return "moon.zzz"
        }
    }

    private var connectionTitle: String {
        switch server.state {
        case .advertising:           return server.remotes.isEmpty ? "Waiting for devices" : "Advertising"
        case let .failed(message):   return message
        case .idle:                  return "Paused"
        }
    }

    private var connectionSubtitle: String {
        switch server.state {
        case .advertising where server.refusing:
            return "Too many wrong codes. Wait a minute, then try again."
        case .advertising: return "Other phones can join with the code"
        case .failed:      return "Tap to retry"
        case .idle:        return "Glide is off"
        }
    }

    // MARK: Pairing code

    private var pairingCodeCard: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text("PAIRING CODE")
                    .font(.caption2.weight(.semibold))
                    .foregroundStyle(.tertiary)
                    .tracking(1)
                Spacer()
                Button {
                    server.regeneratePasscode()
                } label: {
                    Image(systemName: "arrow.clockwise")
                }
                .buttonStyle(.plain)
                .foregroundStyle(.secondary)
                .help("Generate a new code")
            }
            Text(formattedPasscode)
                .font(.system(size: 28, weight: .semibold, design: .rounded))
                .monospacedDigit()
                .tracking(6)
            Text("Enter this on each iPhone to pair. Changing it disconnects everyone. The connection is encrypted.")
                .font(.caption)
                .foregroundStyle(.secondary)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.quaternary.opacity(0.5), in: RoundedRectangle(cornerRadius: 12, style: .continuous))
    }

    private var formattedPasscode: String {
        let code = server.passcode
        guard code.count == 6 else { return code }
        let mid = code.index(code.startIndex, offsetBy: 3)
        return "\(code[..<mid]) \(code[mid...])"
    }

    // MARK: Preferences

    private var preferences: some View {
        VStack(alignment: .leading, spacing: 14) {
            speedRow(title: "Pointer acceleration", value: $server.sensitivity, range: 1...4)
            speedRow(title: "Scroll speed", value: $server.scrollSpeed, range: 0.3...3.0)

            toggleRow($server.naturalScrolling) {
                Text("Natural scrolling").font(.callout)
            }

            toggleRow($server.smoothing) {
                VStack(alignment: .leading, spacing: 1) {
                    Text("Motion smoothing").font(.callout)
                    Text("Evens out choppy Wi-Fi, adds a little delay")
                        .font(.caption2).foregroundStyle(.secondary)
                }
            }

            toggleRow(Binding(get: { server.launchAtLogin }, set: { server.setLaunchAtLogin($0) })) {
                Text("Open at login").font(.callout)
            }
        }
    }

    /// Label on the left, switch flush right, like System Settings.
    private func toggleRow<Label: View>(_ isOn: Binding<Bool>,
                                        @ViewBuilder label: () -> Label) -> some View {
        HStack(spacing: 12) {
            label().frame(maxWidth: .infinity, alignment: .leading)
            Toggle("", isOn: isOn)
                .toggleStyle(.switch)
                .labelsHidden()
        }
    }

    private func speedRow(title: String, value: Binding<Double>,
                          range: ClosedRange<Double>) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title.uppercased())
                .font(.caption2.weight(.semibold))
                .foregroundStyle(.tertiary)
                .tracking(0.8)
            HStack(spacing: 8) {
                Image(systemName: "tortoise").foregroundStyle(.secondary)  // slow
                Slider(value: value, in: range)
                Image(systemName: "hare").foregroundStyle(.secondary)      // fast
            }
        }
    }

    // MARK: Footer

    private var footer: some View {
        HStack {
            Text("v\(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "")")
                .font(.caption2).foregroundStyle(.tertiary)
            Spacer()
            Button("Check for Updates…") { updates.check() }
                .buttonStyle(.plain)
                .font(.caption)
                .foregroundStyle(.secondary)
                .disabled(!updates.canCheck)
            Spacer()
            Button("Quit Glide") { NSApplication.shared.terminate(nil) }
                .buttonStyle(.plain)
                .font(.caption)
                .foregroundStyle(.secondary)
        }
    }
}
