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
    }

    // MARK: Artwork / visualizer

    private var artwork: some View {
        ZStack {
            RoundedRectangle(cornerRadius: 28, style: .continuous)
                .fill(Glide.surface)
                .overlay(
                    RoundedRectangle(cornerRadius: 28, style: .continuous)
                        .stroke(Glide.surfaceStroke, lineWidth: 1)
                )
            VStack(spacing: 18) {
                Equalizer(active: isPlaying)
                VStack(spacing: 3) {
                    Text("Media Remote")
                        .font(.title3.weight(.bold))
                        .foregroundStyle(.white)
                    Text(isPlaying ? "Playing on your Mac" : "Paused")
                        .font(.caption)
                        .foregroundStyle(.white.opacity(0.5))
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
                    .shadow(color: prominent ? Glide.accent.opacity(0.5) : .clear,
                            radius: 18, y: 8)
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
    @State private var phase = false
    private let bars = 5
    private let heights: [CGFloat] = [0.45, 0.9, 0.6, 1.0, 0.5]

    var body: some View {
        HStack(alignment: .center, spacing: 7) {
            ForEach(0..<bars, id: \.self) { i in
                Capsule()
                    .fill(Glide.accentGradient)
                    .frame(width: 9, height: barHeight(i))
                    .animation(
                        .easeInOut(duration: 0.5 + Double(i) * 0.08)
                        .repeatForever(autoreverses: true),
                        value: phase)
            }
        }
        .frame(height: 76)
        .onAppear { phase = true }
    }

    private func barHeight(_ i: Int) -> CGFloat {
        guard active else { return 16 }
        let base = heights[i % heights.count]
        return phase ? 18 + base * 56 : 18 + (1 - base) * 56
    }
}
