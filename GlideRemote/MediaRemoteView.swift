//
//  MediaRemoteView.swift
//  Glide (iOS remote)
//
//  Remote-control mode: media transport and volume, driving the Mac's system
//  media keys. Because we don't receive "now playing" metadata, the UI stays
//  abstract and animated rather than pretending to show track info.
//

import SwiftUI

struct MediaPane: View {
    @EnvironmentObject private var client: TouchpadClient
    @State private var isPlaying = false

    var body: some View {
        VStack(spacing: 22) {
            artwork
            transport
            volumeBar
            Spacer(minLength: 0)
        }
        .padding(.top, 6)
        #if DEBUG
        .task {
            guard LaunchFlags.remote else { return }
            try? await Task.sleep(for: .seconds(1))
            isPlaying = true
        }
        #endif
    }

    // MARK: Artwork / visualizer

    private var artwork: some View {
        ZStack {
            GlassPanel()
            VStack(spacing: 10) {
                Equalizer(active: isPlaying)
                VStack(spacing: 3) {
                    Text("Media Remote")
                        .font(.title3.weight(.bold))
                        .foregroundStyle(.white)
                    Text(isPlaying ? "Playing on your Mac" : "Paused")
                        .font(.caption)
                        .foregroundStyle(.white.opacity(0.68))
                }
            }
        }
        .frame(maxWidth: .infinity)
        .frame(height: 230)
    }

    // MARK: Transport

    private var transport: some View {
        HStack(spacing: 18) {
            TransportButton(systemImage: "backward.fill", size: 64, icon: 22) {
                client.send(.media(.previousTrack))
            }
            TransportButton(systemImage: isPlaying ? "pause.fill" : "play.fill",
                            size: 88, icon: 34, prominent: true) {
                isPlaying.toggle()
                client.send(.media(.playPause))
            }
            TransportButton(systemImage: "forward.fill", size: 64, icon: 22) {
                client.send(.media(.nextTrack))
            }
        }
    }

    // MARK: Volume

    private var volumeBar: some View {
        HStack(spacing: 12) {
            VolumeButton(systemImage: "speaker.wave.1.fill") {
                client.send(.media(.volumeDown))
            }
            VolumeButton(systemImage: "speaker.slash.fill", wide: true) {
                client.send(.media(.mute))
            }
            VolumeButton(systemImage: "speaker.wave.3.fill") {
                client.send(.media(.volumeUp))
            }
        }
        .frame(height: 58)
    }
}

// MARK: - Components

private struct TransportButton: View {
    let systemImage: String
    var size: CGFloat
    var icon: CGFloat
    var prominent: Bool = false
    let action: () -> Void

    var body: some View {
        Button {
            Haptics.click()
            action()
        } label: {
            ZStack {
                Circle()
                    .fill(prominent ? AnyShapeStyle(Glide.accentGradient) : AnyShapeStyle(Glide.surface))
                    .overlay(Circle().stroke(Glide.surfaceStroke, lineWidth: prominent ? 0 : 1))
                Image(systemName: systemImage)
                    .font(.system(size: icon, weight: .bold))
                    .foregroundStyle(.white)
            }
            .frame(width: size, height: size)
        }
        .buttonStyle(PressableStyle())
    }
}

private struct VolumeButton: View {
    let systemImage: String
    var wide: Bool = false
    let action: () -> Void

    var body: some View {
        Button {
            Haptics.soft()
            action()
        } label: {
            Image(systemName: systemImage)
                .font(.body.weight(.semibold))
                .foregroundStyle(.white)
                .frame(maxWidth: wide ? .infinity : nil, maxHeight: .infinity)
                .frame(width: wide ? nil : 92)
                .glassCard(cornerRadius: 18)
        }
        .buttonStyle(PressableStyle())
    }
}

/// A row of bars that gently dance while "playing" and rest when paused.
private struct Equalizer: View {
    let active: Bool
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var phase = false
    private let heights: [CGFloat] = [0.16, 0.42, 0.73, 0.5, 1, 0.84, 0.36, 0.64, 0.25]

    var body: some View {
        HStack(alignment: .center, spacing: 5) {
            ForEach(heights.indices, id: \.self) { i in
                Capsule()
                    .fill(LinearGradient(colors: [Glide.accent, Glide.blue], startPoint: .top, endPoint: .bottom))
                    .frame(width: 6, height: barHeight(i))
                    .animation(
                        reduceMotion || !active ? nil : .easeInOut(duration: 0.4 + Double(i) * 0.04)
                        .repeatForever(autoreverses: true),
                        value: phase)
            }
        }
        .frame(height: 76)
        .onChange(of: active, initial: true) { _, playing in phase = playing }
    }

    private func barHeight(_ i: Int) -> CGFloat {
        guard active else { return 6 + 24 * heights[i] }
        let base = heights[i]
        return phase ? 18 + base * 56 : 18 + (1 - base) * 56
    }
}
