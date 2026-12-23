//
//  RemoteView.swift
//  Glide (iOS remote)
//
//  The connected experience: a shared top bar, a segmented Trackpad / Remote
//  switcher, and a sliding container holding both modes. There is deliberately
//  no swipe-to-page so the trackpad keeps every horizontal gesture.
//

import SwiftUI

/// The two things an iPhone can be in Glide.
enum RemoteMode: Int, CaseIterable, Identifiable {
    case trackpad, remote
    var id: Int { rawValue }
    var title: String { self == .trackpad ? "Trackpad" : "Remote" }
    var icon: String { self == .trackpad ? "rectangle.and.hand.point.up.left" : "play.circle" }
}

struct ConnectedView: View {
    @EnvironmentObject private var client: TouchpadClient
    @State private var mode: RemoteMode = .trackpad
    @State private var keyboardActive = false
    /// Sticky modifiers: tap ⌘ then C for ⌘C. They apply to the next key and
    /// then release, like Sticky Keys on a Mac.
    @State private var modifiers: GlideModifiers = []

    /// Screenshots show the app as it looks with a real Mac.
    private var hidesDemoMac: Bool {
        #if DEBUG
        LaunchFlags.connected
        #else
        false
        #endif
    }

    private var hostName: String {
        if hidesDemoMac { return "MacBook Pro" }
        if case let .connected(name) = client.connection { return name }
        return "Mac"
    }

    var body: some View {
        VStack(spacing: 14) {
            topBar
                .padding(.horizontal, 16)
            ModeSwitcher(selection: $mode)
                .padding(.horizontal, 16)

            if client.isDemo, !hidesDemoMac {
                DemoMacView(mac: client.demo)
                    .padding(.horizontal, 16)
            }

            // A custom slide container instead of a swipeable TabView. The
            // trackpad needs every horizontal gesture for the cursor, so there
            // is deliberately no swipe-to-page — modes switch only via the
            // segmented control above. Each pane insets itself, so a gap shows
            // between the cards as they slide.
            GeometryReader { geo in
                HStack(spacing: 0) {
                    TrackpadPane(keyboardActive: $keyboardActive, modifiers: $modifiers,
                                 sendKey: sendKeyboard)
                        .padding(.horizontal, 16)
                        .frame(width: geo.size.width)
                    MediaPane()
                        .padding(.horizontal, 16)
                        .frame(width: geo.size.width)
                }
                .frame(width: geo.size.width, alignment: .leading)
                .offset(x: mode == .trackpad ? 0 : -geo.size.width)
                .animation(.spring(response: 0.42, dampingFraction: 0.86), value: mode)
            }
            .clipped()
        }
        .padding(.top, 8)
        .padding(.bottom, 12)
        .background(
            KeyboardCapture(isActive: $keyboardActive, send: sendKeyboard)
                .frame(width: 0, height: 0)
        )
        #if DEBUG
        .onAppear { if LaunchFlags.remote { mode = .remote; client.send(.media(.playPause)) } }
        #endif
        .onChange(of: mode) { _, newMode in
            if newMode != .trackpad { keyboardActive = false }
        }
        .onChange(of: mode, initial: true) { _, mode in client.watchesMedia = mode == .remote }
        .onDisappear { client.watchesMedia = false }
        .onChange(of: keyboardActive) { _, active in
            if !active { modifiers = [] }
        }
    }

    /// Keyboard output, with any armed modifiers folded in. Typed characters
    /// become shortcuts while a modifier is armed.
    private func sendKeyboard(_ message: GlideMessage) {
        let mods = modifiers
        guard !mods.isEmpty else { client.send(message); return }
        switch message {
        case let .text(string):
            for character in string { client.send(.shortcut(String(character), mods)) }
        case let .key(key, extra):
            client.send(.key(key, mods.union(extra)))
        default:
            client.send(message)
        }
        modifiers = []
    }

    // MARK: Top bar

    private var topBar: some View {
        HStack(spacing: 12) {
            Button {
                Haptics.select()
                client.disconnect()
            } label: {
                Image(systemName: "chevron.left")
                    .font(.body.weight(.semibold))
                    .foregroundStyle(.white)
                    .frame(width: 40, height: 40)
                    .glassCard(cornerRadius: 13)
            }
            .buttonStyle(PressableStyle())

            HStack(spacing: 7) {
                Circle().fill(Glide.accent).frame(width: 8, height: 8)
                    .shadow(color: Glide.accent, radius: 5)
                Text(hostName)
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(.white)
                    .lineLimit(1)
            }
            .padding(.horizontal, 14)
            .frame(height: 40)
            .glassCard(cornerRadius: 13)

            Spacer()

            if mode == .trackpad {
                Button {
                    Haptics.select()
                    keyboardActive.toggle()
                } label: {
                    Image(systemName: keyboardActive ? "keyboard.chevron.compact.down" : "keyboard")
                        .font(.body.weight(.semibold))
                        .foregroundStyle(keyboardActive ? Glide.accent : .white)
                        .frame(width: 40, height: 40)
                        .glassCard(cornerRadius: 13)
                }
                .buttonStyle(PressableStyle())
                .transition(.scale.combined(with: .opacity))
            }
        }
        .animation(.spring(response: 0.3, dampingFraction: 0.8), value: mode)
    }
}

// MARK: - Mode switcher

private struct ModeSwitcher: View {
    @Binding var selection: RemoteMode
    @Namespace private var ns

    var body: some View {
        HStack(spacing: 4) {
            ForEach(RemoteMode.allCases) { mode in
                Button {
                    Haptics.select()
                    selection = mode
                } label: {
                    HStack(spacing: 6) {
                        Image(systemName: mode.icon)
                        Text(mode.title)
                    }
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(selection == mode ? .white : .white.opacity(0.67))
                    .frame(maxWidth: .infinity)
                    .frame(height: 38)
                    .background {
                        if selection == mode {
                            Capsule()
                                .fill(Glide.accentGradient)
                                .overlay(Capsule().strokeBorder(.white.opacity(0.25)))
                                .matchedGeometryEffect(id: "switcher", in: ns)
                        }
                    }
                }
                .buttonStyle(.plain)
            }
        }
        .padding(4)
        .background(Glide.surface, in: Capsule())
        .overlay(Capsule().stroke(Glide.surfaceStroke, lineWidth: 1))
        .animation(.spring(response: 0.35, dampingFraction: 0.8), value: selection)
    }
}

// MARK: - Trackpad pane

private struct TrackpadPane: View {
    @EnvironmentObject private var client: TouchpadClient
    @Binding var keyboardActive: Bool
    @Binding var modifiers: GlideModifiers
    let sendKey: (GlideMessage) -> Void
    @State private var touching = false

    var body: some View {
        VStack(spacing: 14) {
            trackpad
            buttonRow
            if keyboardActive { specialKeysBar }
        }
    }

    private var trackpad: some View {
        TrackpadSurface(send: client.send, flush: client.flushMotion, touching: $touching)
            .background {
                ViewThatFits(in: .vertical) {
                    VStack(spacing: 12) {
                        Image("Glider")
                            .resizable()
                            .frame(width: 48, height: 48)
                            .accessibilityHidden(true)
                        Text("Slide to move · Tap to click")
                            .font(.subheadline.weight(.medium))
                            .foregroundStyle(.white.opacity(0.78))
                        Text("Two fingers to scroll\nThree for Mission Control & Spaces")
                            .font(.caption)
                            .lineSpacing(4)
                            .foregroundStyle(.white.opacity(0.56))
                    }
                    .multilineTextAlignment(.center)
                    .opacity(touching ? 0 : 0.72)
                    .animation(touching ? .easeOut(duration: 0.14) : .easeIn(duration: 0.55).delay(1.1),
                               value: touching)
                    Color.clear
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background { GlassPanel() }
            .clipShape(RoundedRectangle(cornerRadius: 28, style: .continuous))
            // Touches near the screen edges go to the trackpad first
            // instead of waiting on (or being taken by) iOS's edge swipes.
            .defersSystemGestures(on: .all)
    }

    private var buttonRow: some View {
        HStack(spacing: 12) {
            ClickButton(label: "Left", systemImage: "cursorarrow.click") {
                client.send(.click(.left))
            }
            ClickButton(label: "Right", systemImage: "cursorarrow.click.2") {
                client.send(.click(.right))
            }
        }
        .frame(height: 64)
    }

    private var specialKeysBar: some View {
        VStack(spacing: 8) {
            HStack(spacing: 8) {
                ModifierKey(symbol: "⌘", modifier: .command, selection: $modifiers)
                ModifierKey(symbol: "⌥", modifier: .option, selection: $modifiers)
                ModifierKey(symbol: "⌃", modifier: .control, selection: $modifiers)
                ModifierKey(symbol: "⇧", modifier: .shift, selection: $modifiers)
                SpecialKey("esc") { sendKey(.key(.escape, [])) }
                SpecialKey(systemImage: "arrow.right.to.line") { sendKey(.key(.tab, [])) }
            }
            HStack(spacing: 8) {
                SpecialKey(systemImage: "arrow.left") { sendKey(.key(.left, [])) }
                SpecialKey(systemImage: "arrow.up") { sendKey(.key(.up, [])) }
                SpecialKey(systemImage: "arrow.down") { sendKey(.key(.down, [])) }
                SpecialKey(systemImage: "arrow.right") { sendKey(.key(.right, [])) }
                SpecialKey(systemImage: "delete.right") { sendKey(.key(.forwardDelete, [])) }
            }
        }
        .frame(height: 96)
        .transition(.move(edge: .bottom).combined(with: .opacity))
    }
}

// MARK: - Shared components

struct ClickButton: View {
    let label: String
    let systemImage: String
    let action: () -> Void

    var body: some View {
        Button {
            Haptics.click()
            action()
        } label: {
            HStack(spacing: 8) {
                Image(systemName: systemImage)
                Text(label).font(.body.weight(.semibold))
            }
            .foregroundStyle(.white)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .glassCard(cornerRadius: 18)
        }
        .buttonStyle(PressableStyle())
    }
}

/// A sticky modifier toggle: lit while armed.
struct ModifierKey: View {
    let symbol: String
    let modifier: GlideModifiers
    @Binding var selection: GlideModifiers

    private var isOn: Bool { selection.contains(modifier) }

    var body: some View {
        Button {
            Haptics.select()
            if isOn { selection.remove(modifier) } else { selection.insert(modifier) }
        } label: {
            Text(symbol)
                .font(.callout.weight(.semibold))
                .foregroundStyle(.white)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background {
                    if isOn {
                        RoundedRectangle(cornerRadius: 12, style: .continuous).fill(Glide.accentGradient)
                    }
                }
                .glassCard(cornerRadius: 12)
        }
        .buttonStyle(PressableStyle())
        .accessibilityLabel(Text(symbol))
        .accessibilityAddTraits(isOn ? .isSelected : [])
    }
}

struct SpecialKey: View {
    private let text: String?
    private let systemImage: String?
    private let action: () -> Void

    init(_ text: String, action: @escaping () -> Void) {
        self.text = text; self.systemImage = nil; self.action = action
    }
    init(systemImage: String, action: @escaping () -> Void) {
        self.text = nil; self.systemImage = systemImage; self.action = action
    }

    var body: some View {
        Button {
            Haptics.soft()
            action()
        } label: {
            Group {
                if let text { Text(text).font(.footnote.weight(.semibold)) }
                else if let systemImage { Image(systemName: systemImage).font(.footnote.weight(.bold)) }
            }
            .foregroundStyle(.white)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .glassCard(cornerRadius: 12)
        }
        .buttonStyle(PressableStyle())
    }
}
