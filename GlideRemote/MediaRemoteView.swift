//
//  MediaRemoteView.swift
//  Glide (iOS remote)
//
//  Remote-control mode: media transport and volume, driving the Mac's system
//  media keys. The Mac reports what it's playing, so the button and the bars
//  show its real state, whoever started or stopped the music. When it can't
//  tell, nothing here guesses: the button is a plain play/pause toggle.
//

import SwiftUI

struct MediaPane: View {
    @EnvironmentObject private var client: TouchpadClient
    @State private var presses = 0
    @State private var dancing = false

    private var title: String {
        guard let playing = client.nowPlaying else { return "Media Remote" }
        if !playing.title.isEmpty { return playing.title }
        if !playing.app.isEmpty { return playing.app }
        return playing.playing ? "Playing on your Mac" : "Nothing playing"
    }

    private var detail: String {
        guard let playing = client.nowPlaying else { return "Controls what’s playing on your Mac" }
        let source = playing.artist.isEmpty && !playing.title.isEmpty ? playing.app : playing.artist
        if playing.playing { return source.isEmpty ? "Playing" : source }
        if playing.title.isEmpty && playing.app.isEmpty { return "Start something on your Mac" }
        return source.isEmpty ? "Paused" : "Paused · \(source)"
    }

    private var playIcon: String {
        guard let playing = client.nowPlaying else { return "playpause.fill" }
        return playing.playing ? "pause.fill" : "play.fill"
    }

    var body: some View {
        VStack(spacing: 22) {
            artwork
            transport
            volumeBar
            Spacer(minLength: 0)
        }
        .padding(.top, 6)
        .task(id: presses) {
            guard presses > 0 else { return }
            dancing = true
            try? await Task.sleep(for: .seconds(1.6))
            if !Task.isCancelled { dancing = false }
        }
    }

    // MARK: Artwork / visualizer

    private var artwork: some View {
        ZStack {
            GlassPanel()
            VStack(spacing: 10) {
                Equalizer(active: client.nowPlaying?.playing ?? dancing)
                VStack(spacing: 3) {
                    Text(title)
                        .font(.title3.weight(.bold))
                        .foregroundStyle(.white)
                    Text(detail)
                        .font(.caption)
                        .foregroundStyle(.white.opacity(0.68))
                }
                .lineLimit(1)
                .padding(.horizontal, 20)
                .accessibilityElement(children: .combine)
            }
        }
        .frame(maxWidth: .infinity)
        .frame(height: 230)
    }

    // MARK: Transport

    private var transport: some View {
        HStack(spacing: 18) {
            TransportButton(systemImage: "backward.fill", size: 64, icon: 22) {
                presses += 1
                client.send(.media(.previousTrack))
            }
            TransportButton(systemImage: playIcon, size: 88, icon: 34, prominent: true) {
                presses += 1
                client.send(.media(.playPause))
            }
            TransportButton(systemImage: "forward.fill", size: 64, icon: 22) {
                presses += 1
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

/// A row of bars that dance while the Mac is playing, or, when it can't
/// tell, for a moment after a press.
private struct Equalizer: View {
    let active: Bool
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    private let heights: [CGFloat] = [0.16, 0.42, 0.73, 0.5, 1, 0.84, 0.36, 0.64, 0.25]

    // Heights come from the clock, not a repeatForever animation, which keeps running after a pause.
    var body: some View {
        TimelineView(.animation(paused: !active || reduceMotion)) { context in
            HStack(alignment: .center, spacing: 5) {
                ForEach(heights.indices, id: \.self) { i in
                    Capsule()
                        .fill(.white)
                        .frame(width: 6, height: barHeight(i, at: context.date))
                        .animation(reduceMotion ? nil : .easeOut(duration: 0.25), value: active)
                }
            }
        }
        .frame(height: 76)
    }

    private func barHeight(_ i: Int, at date: Date) -> CGFloat {
        let base = heights[i]
        guard active else { return 14 + 52 * base }
        guard !reduceMotion else { return 18 + 56 * base }
        let sweep = 0.4 + Double(i) * 0.04
        let mix = (1 - cos(date.timeIntervalSinceReferenceDate * .pi / sweep)) / 2
        return 18 + 56 * (base + (1 - 2 * base) * mix)
    }
}
