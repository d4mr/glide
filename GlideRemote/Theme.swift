import SwiftUI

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

struct GlassPanel: View {
    // Generate once so the texture stays fixed while gestures and controls animate.
    private static let grain: CGImage = {
        let width = 192
        var seed: UInt32 = 327
        let bytes = (0..<(width * width)).map { _ -> UInt8 in
            seed = seed &* 1664525 &+ 1013904223
            let sample = Double(seed >> 24) / 255
            return UInt8(sample * sample * 255)
        }
        return CGImage(width: width, height: width, bitsPerComponent: 8, bitsPerPixel: 8,
                       bytesPerRow: width, space: CGColorSpaceCreateDeviceGray(),
                       bitmapInfo: [], provider: CGDataProvider(data: Data(bytes) as CFData)!,
                       decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
    }()

    var body: some View {
        let rim = RoundedRectangle(cornerRadius: 28, style: .continuous)
        rim.fill(LinearGradient(colors: [Color(white: 0.107), Color(white: 0.055)],
                                startPoint: .topLeading, endPoint: .bottomTrailing))
            .overlay {
                Image(decorative: Self.grain, scale: 2)
                    .interpolation(.none)
                    .resizable(resizingMode: .tile)
                    .opacity(0.04)
                    .clipShape(rim)
            }
            .overlay {
                rim.strokeBorder(LinearGradient(colors: [.white.opacity(0.19), .white.opacity(0.055)],
                                                startPoint: .topLeading, endPoint: .bottomTrailing))
            }
            .allowsHitTesting(false)
    }
}
