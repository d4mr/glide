//
//  DemoMac.swift
//  Glide (iOS remote)
//
//  A pretend Mac for trying Glide without one. It takes the same messages a
//  real host would and plays them out on a small desktop: pointer, clicks,
//  drags, scrolling, Spaces, Mission Control, typing and media keys.
//

import SwiftUI

@MainActor
final class DemoMac: ObservableObject {
    /// The desktop's own coordinate space; the view scales it to fit.
    static let screen = CGSize(width: 384, height: 200)
    static let windowSize = CGSize(width: 214, height: 128)
    static let titleBar: CGFloat = 20
    static let rowHeight: CGFloat = 20
    static let rows = ["Pointer uses your Mac’s own curve", "Tap to click", "Two-finger tap to right-click",
                       "Tap, then drag to move windows", "Two fingers to scroll", "Three up for Mission Control",
                       "Three across to switch Spaces", "Type with the keyboard button", "Sticky ⌘ ⌥ ⌃ ⇧",
                       "Remote for music and volume", "Encrypted on your Wi-Fi", "Nothing leaves your network"]
    static var maxScroll: CGFloat { CGFloat(rows.count) * rowHeight - (windowSize.height - titleBar) }

    @Published private(set) var pointer = CGPoint.zero
    @Published private(set) var window = CGPoint.zero
    @Published private(set) var scroll: CGFloat = 0
    @Published private(set) var selected: Int?
    @Published private(set) var menu: CGPoint?
    @Published private(set) var space = 0
    @Published private(set) var overview = false
    @Published private(set) var typed = ""
    @Published private(set) var playing = false
    @Published private(set) var volume = 8
    @Published private(set) var clicks = 0

    private var dragging = false
    private var track = 0
    private static let tracks = ["Long Throw", "Thermals", "Soft Landing"]
    var nowPlaying: GlideNowPlaying {
        GlideNowPlaying(playing: playing, title: Self.tracks[track], artist: "The Paper Gliders", app: "Music")
    }

    init() { reset() }

    func reset() {
        pointer = CGPoint(x: 250, y: 118)
        window = CGPoint(x: 36, y: 34)
        scroll = 0
        selected = nil
        menu = nil
        space = 0
        overview = false
        typed = ""
        playing = false
        volume = 8
        track = 0
        dragging = false
    }

    func handle(_ message: GlideMessage) {
        switch message {
        case let .move(dx, dy, _):
            // Gentle gain that rises with speed, like a trackpad.
            let speed = CGFloat(hypot(dx, dy))
            let gain = 0.75 + min(speed / 10, 1.1)
            let from = pointer
            pointer.x = min(max(pointer.x + CGFloat(dx) * gain, 0), Self.screen.width - 4)
            pointer.y = min(max(pointer.y + CGFloat(dy) * gain, 0), Self.screen.height - 4)
            if dragging {
                window.x += pointer.x - from.x
                window.y = max(14, window.y + pointer.y - from.y)
            }
        case let .scroll(_, dy, _):
            guard space == 0, !overview else { return }
            scroll = min(max(scroll - CGFloat(dy), 0), Self.maxScroll)
        case .click(.left):
            clicks += 1
            menu = nil
            overview = false
            if let row = row(at: pointer) { selected = row }
        case .click(.right):
            clicks += 1
            menu = pointer
        case .mouseDown:
            menu = nil
            dragging = space == 0 && !overview
                && CGRect(origin: window, size: Self.windowSize).contains(pointer)
        case .mouseUp:
            dragging = false
        case let .key(key, modifiers) where modifiers.contains(.control):
            menu = nil
            switch key {
            case .right: space = 1
            case .left: space = 0
            case .up: overview = true
            case .down: overview = false
            default: break
            }
        case let .key(key, _):
            switch key {
            case .delete: if !typed.isEmpty { typed.removeLast() }
            case .space: type(" ")
            case .return, .escape: typed = ""
            default: break
            }
        case let .text(string):
            type(string)
        case let .media(key):
            switch key {
            case .playPause: playing.toggle()
            case .nextTrack: track = (track + 1) % Self.tracks.count
            case .previousTrack: track = (track + Self.tracks.count - 1) % Self.tracks.count
            case .volumeUp: volume = min(volume + 1, 16)
            case .volumeDown: volume = max(volume - 1, 0)
            case .mute: volume = volume == 0 ? 8 : 0
            default: break
            }
        default:
            break
        }
    }

    private func type(_ string: String) {
        typed = String((typed + string).suffix(26))
    }

    private func row(at point: CGPoint) -> Int? {
        let list = CGRect(x: window.x, y: window.y + Self.titleBar,
                          width: Self.windowSize.width, height: Self.windowSize.height - Self.titleBar)
        guard space == 0, list.contains(point) else { return nil }
        let index = Int((point.y - list.minY + scroll) / Self.rowHeight)
        return Self.rows.indices.contains(index) ? index : nil
    }
}

struct DemoMacView: View {
    @ObservedObject var mac: DemoMac

    var body: some View {
        GeometryReader { geo in
            desktop
                .frame(width: DemoMac.screen.width, height: DemoMac.screen.height, alignment: .topLeading)
                .scaleEffect(geo.size.width / DemoMac.screen.width, anchor: .topLeading)
        }
        .aspectRatio(DemoMac.screen.width / DemoMac.screen.height, contentMode: .fit)
        .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
        .overlay {
            RoundedRectangle(cornerRadius: 14, style: .continuous).strokeBorder(.white.opacity(0.18))
        }
        .frame(maxWidth: 520)
        .accessibilityElement()
        .accessibilityLabel("Demo Mac screen")
    }

    private var desktop: some View {
        ZStack(alignment: .topLeading) {
            LinearGradient(colors: [Color(red: 0.03, green: 0.03, blue: 0.82), Color(red: 0, green: 0, blue: 0.24)],
                           startPoint: .top, endPoint: .bottom)

            HStack(spacing: 0) {
                firstSpace.frame(width: DemoMac.screen.width, height: DemoMac.screen.height)
                secondSpace.frame(width: DemoMac.screen.width, height: DemoMac.screen.height)
            }
            .offset(x: mac.space == 0 ? 0 : -DemoMac.screen.width)
            .animation(.spring(response: 0.45, dampingFraction: 0.9), value: mac.space)
            .frame(width: DemoMac.screen.width, alignment: .leading)

            menuBar
            if let point = mac.menu { contextMenu.offset(x: min(point.x, 290), y: min(point.y, 128)) }

            Image(systemName: "cursorarrow")
                .font(.system(size: 15, weight: .medium))
                .foregroundStyle(.white)
                .shadow(color: .black.opacity(0.6), radius: 1.5, y: 1)
                .keyframeAnimator(initialValue: 1.0, trigger: mac.clicks) { view, scale in
                    view.scaleEffect(scale, anchor: .topLeading)
                } keyframes: { _ in
                    CubicKeyframe(0.8, duration: 0.07)
                    SpringKeyframe(1, duration: 0.2)
                }
                .offset(x: mac.pointer.x, y: mac.pointer.y)
        }
    }

    private var menuBar: some View {
        HStack(spacing: 9) {
            Image("Glider").resizable().frame(width: 10, height: 10)
            Text("Demo").fontWeight(.bold)
            if !mac.typed.isEmpty { Text(mac.typed).foregroundStyle(Glide.accent) }
            Spacer()
            Image(systemName: mac.playing ? "pause.fill" : "play.fill")
            Image(systemName: mac.volume == 0 ? "speaker.slash.fill" : "speaker.wave.2.fill")
            Text("\(mac.volume * 100 / 16)%").monospacedDigit()
        }
        .font(.system(size: 8.5, weight: .medium))
        .foregroundStyle(.white)
        .padding(.horizontal, 10)
        .frame(width: DemoMac.screen.width, height: 14)
        .background(.black.opacity(0.35))
    }

    private var firstSpace: some View {
        ZStack(alignment: .topLeading) {
            Color.clear
            VStack(spacing: 0) {
                HStack(spacing: 4) {
                    ForEach([Color.red, .yellow, .green], id: \.self) { Circle().fill($0).frame(width: 6, height: 6) }
                    Spacer()
                }
                .overlay { Text("Things to try").font(.system(size: 8.5, weight: .semibold)) }
                .padding(.horizontal, 7)
                .frame(height: DemoMac.titleBar)
                .background(Color(white: 0.2))

                Color(white: 0.11).overlay(alignment: .topLeading) {
                    VStack(spacing: 0) {
                        ForEach(Array(DemoMac.rows.enumerated()), id: \.offset) { index, title in
                            Text(title)
                                .font(.system(size: 9.5))
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .padding(.horizontal, 9)
                                .frame(height: DemoMac.rowHeight)
                                .background(mac.selected == index ? Glide.blue : .clear)
                        }
                    }
                    .offset(y: -mac.scroll)
                }
                .clipped()
            }
            .foregroundStyle(.white)
            .frame(width: DemoMac.windowSize.width, height: DemoMac.windowSize.height)
            .clipShape(RoundedRectangle(cornerRadius: 8, style: .continuous))
            .shadow(color: .black.opacity(0.45), radius: 10, y: 5)
            .offset(x: mac.window.x, y: mac.window.y)
        }
        .scaleEffect(mac.overview ? 0.58 : 1)
        .animation(.spring(response: 0.4, dampingFraction: 0.85), value: mac.overview)
    }

    private var secondSpace: some View {
        VStack(spacing: 6) {
            Image("Glider").resizable().frame(width: 44, height: 44)
            Text("Desktop 2").font(.system(size: 13, weight: .semibold))
            Text("Three fingers the other way to go back").font(.system(size: 9)).opacity(0.7)
        }
        .foregroundStyle(.white)
    }

    private var contextMenu: some View {
        VStack(alignment: .leading, spacing: 5) {
            Text("Open"); Text("Copy"); Text("Share…")
        }
        .font(.system(size: 9))
        .foregroundStyle(.white)
        .padding(.horizontal, 10).padding(.vertical, 7)
        .frame(width: 84, alignment: .leading)
        .background(Color(white: 0.17), in: RoundedRectangle(cornerRadius: 6))
        .overlay { RoundedRectangle(cornerRadius: 6).strokeBorder(.white.opacity(0.15)) }
    }
}
