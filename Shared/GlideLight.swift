import SwiftUI

enum Glide {
    static let accent = Color(red: 0.43, green: 0.82, blue: 1)
    static let blue = Color(red: 0.14, green: 0.32, blue: 1)
    static let accentGradient = LinearGradient(
        colors: [Color(red: 0.16, green: 0.55, blue: 0.98), blue,
                 Color(red: 0.11, green: 0.19, blue: 0.85)],
        startPoint: .topLeading, endPoint: .bottomTrailing)
    static let surface = Color.white.opacity(0.055)
    static let surfaceStroke = Color.white.opacity(0.13)
    static let background = LinearGradient(
        colors: [Color(white: 0.093), Color(white: 0.028)],
        startPoint: .top, endPoint: .bottom)
}
