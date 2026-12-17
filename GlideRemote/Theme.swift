//
//  Theme.swift
//  Glide (iOS remote)
//
//  A small, opinionated design system so the app feels cohesive and premium.
//

import SwiftUI

enum Glide {
    /// One confident accent — a warm signal orange. Used sparingly.
    static let accent = Color(hex: 0xEE6C2D)

    /// A restrained two-stop gradient *within the warm family* (amber → deep
    /// orange) for the few accented surfaces: the selected tab, the play
    /// button, and glows. No cross-hue rainbow.
    static let accentGradient = LinearGradient(
        colors: [Color(hex: 0xFF9A46), Color(hex: 0xE85D1C)],
        startPoint: .topLeading, endPoint: .bottomTrailing)

    /// Warm near-black canvas — two close values for a barely-there gradient
    /// rather than a hue shift.
    static let background = LinearGradient(
        colors: [Color(hex: 0x16130F), Color(hex: 0x0B0A08)],
        startPoint: .top, endPoint: .bottom)

    static let surface = Color.white.opacity(0.055)
    static let surfaceStroke = Color.white.opacity(0.09)
}

extension Color {
    init(hex: UInt32, alpha: Double = 1) {
        self.init(
            .sRGB,
            red: Double((hex >> 16) & 0xFF) / 255,
            green: Double((hex >> 8) & 0xFF) / 255,
            blue: Double(hex & 0xFF) / 255,
            opacity: alpha)
    }
}

/// Frosted-glass card modifier reused for panels and buttons. Real Liquid
/// Glass on iOS 26 and later; a material with a hairline before that.
struct GlassCard: ViewModifier {
    var cornerRadius: CGFloat = 22
    func body(content: Content) -> some View {
        if #available(iOS 26.0, *) {
            content.glassEffect(.regular.interactive(),
                                in: RoundedRectangle(cornerRadius: cornerRadius, style: .continuous))
        } else {
            legacy(content)
        }
    }

    private func legacy(_ content: Content) -> some View {
        content
            .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: cornerRadius, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .stroke(Glide.surfaceStroke, lineWidth: 1)
            )
    }
}

extension View {
    func glassCard(cornerRadius: CGFloat = 22) -> some View {
        modifier(GlassCard(cornerRadius: cornerRadius))
    }
}
