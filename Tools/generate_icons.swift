#!/usr/bin/env swift
//
//  generate_icons.swift
//  Renders Glide's app icon at the sizes both targets need. Run from the
//  repo root:  swift Tools/generate_icons.swift
//
//  Design: a full-bleed aurora gradient with a single, bold, well-padded
//  cursor centered in the safe area — so nothing clips when iOS masks the
//  icon into its rounded-rectangle. Rendered opaque (no alpha) on purpose.
//

import AppKit
import CoreGraphics
import Foundation

func color(_ hex: UInt32) -> CGColor {
    CGColor(red: CGFloat((hex >> 16) & 0xFF) / 255,
            green: CGFloat((hex >> 8) & 0xFF) / 255,
            blue: CGFloat(hex & 0xFF) / 255, alpha: 1)
}

func renderIcon(size: CGFloat) -> CGImage {
    let s = Int(size)
    let cs = CGColorSpaceCreateDeviceRGB()
    // Opaque context (noneSkipLast) → the PNG carries no alpha channel.
    let ctx = CGContext(data: nil, width: s, height: s, bitsPerComponent: 8,
                        bytesPerRow: 0, space: cs,
                        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!

    // Warm amber → deep-orange background gradient (single warm family).
    let grad = CGGradient(colorsSpace: cs,
                          colors: [color(0xFFA64F), color(0xF2741F), color(0xDE5410)] as CFArray,
                          locations: [0, 0.55, 1])!
    ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: size),
                           end: CGPoint(x: size, y: 0), options: [])

    // Soft top-left highlight for depth.
    let glow = CGGradient(colorsSpace: cs,
                          colors: [CGColor(red: 1, green: 1, blue: 1, alpha: 0.30),
                                   CGColor(red: 1, green: 1, blue: 1, alpha: 0)] as CFArray,
                          locations: [0, 1])!
    ctx.drawRadialGradient(glow,
                           startCenter: CGPoint(x: size * 0.32, y: size * 0.78), startRadius: 0,
                           endCenter: CGPoint(x: size * 0.32, y: size * 0.78), endRadius: size * 0.75,
                           options: [])

    // Centered cursor. Authored on a small grid (y measured downward), then
    // scaled and centered so it occupies ~50% height with generous margins.
    let grid: [(CGFloat, CGFloat)] = [
        (0.0, 0.0),    // tip
        (0.0, 11.6),   // straight left edge down
        (3.1, 8.9),    // inner notch
        (5.0, 13.3),   // left tail
        (6.9, 12.5),
        (4.8, 8.1),
        (8.2, 8.1),    // right shoulder
    ]
    let bboxW: CGFloat = 8.2, bboxH: CGFloat = 13.3
    let scale = size * 0.5 / bboxH
    let originX = size / 2 - (bboxW / 2) * scale
    // Nudge up slightly so the visual weight sits centered.
    let originY = size / 2 - (bboxH / 2) * scale
    func pt(_ p: (CGFloat, CGFloat)) -> CGPoint {
        // Flip y (grid is top-down; CG is bottom-up).
        CGPoint(x: originX + p.0 * scale,
                y: size - (originY + p.1 * scale))
    }

    let arrow = CGMutablePath()
    arrow.move(to: pt(grid[0]))
    for p in grid.dropFirst() { arrow.addLine(to: pt(p)) }
    arrow.closeSubpath()

    // Drop shadow for separation from the gradient.
    ctx.saveGState()
    ctx.setShadow(offset: CGSize(width: 0, height: -size * 0.018),
                  blur: size * 0.05,
                  color: CGColor(red: 0.1, green: 0.05, blue: 0.25, alpha: 0.35))
    ctx.addPath(arrow)
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fillPath()
    ctx.restoreGState()

    return ctx.makeImage()!
}

func write(_ image: CGImage, to path: String) {
    let url = URL(fileURLWithPath: path)
    let dest = CGImageDestinationCreateWithURL(url as CFURL, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, image, nil)
    CGImageDestinationFinalize(dest)
    print("wrote \(path)")
}

let root = FileManager.default.currentDirectoryPath
let img1024 = renderIcon(size: 1024)
let img512 = renderIcon(size: 512)

write(img1024, to: "\(root)/GlideRemote/Assets.xcassets/AppIcon.appiconset/icon-1024.png")
write(img1024, to: "\(root)/GlideHost/Assets.xcassets/AppIcon.appiconset/icon-1024.png")
write(img512, to: "\(root)/GlideHost/Assets.xcassets/AppIcon.appiconset/icon-512.png")
