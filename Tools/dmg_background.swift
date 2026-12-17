#!/usr/bin/env swift
//
//  dmg_background.swift
//  Draws the background of Glide's disk-image window, at 1x and 2x.
//
//    swiftc -O Tools/dmg_background.swift -o /tmp/dmg_bg
//    /tmp/dmg_bg <out-dir> [preview <Glide.app>]
//
//  (Compiled, not run with `swift`: Swift 6.3's interpreter can't resolve
//  some AppKit bridging symbols this file uses.)
//
//  Writes background.png and background@2x.png (combine them with tiffutil
//  for Finder). With `preview`, also writes preview.png: the window as
//  Finder will show it, with the real icons, for checking the layout.
//
//  Layout (points, top-left origin) is shared with Tools/dmg_settings.py:
//  window 640×400, Glide centered at (170, 196), Applications at (470, 196),
//  icons 112 pt.
//

import AppKit

let W: CGFloat = 640, H: CGFloat = 400
/// The image is far larger than the window: Finder paints a background only
/// at its own size and leaves the rest white, which shows when a tiling
/// window manager (AeroSpace, yabai) resizes the window. Only the top-left
/// 640×400 is designed; the rest continues the fill.
let canvasW: CGFloat = 3200, canvasH: CGFloat = 2000
let glideCenter = CGPoint(x: 170, y: 196)
let appsCenter = CGPoint(x: 470, y: 196)
let iconSize: CGFloat = 112

func rgb(_ hex: UInt32, _ a: CGFloat = 1) -> NSColor {
    NSColor(srgbRed: CGFloat((hex >> 16) & 0xFF) / 255, green: CGFloat((hex >> 8) & 0xFF) / 255,
            blue: CGFloat(hex & 0xFF) / 255, alpha: a)
}

/// Runs `draw` in a top-left-origin context at `scale`, returns PNG data.
func render(scale: CGFloat, width: CGFloat = canvasW, height: CGFloat = canvasH,
            _ draw: (CGContext) -> Void) -> Data {
    let (W, H) = (width, height)
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W * scale), pixelsHigh: Int(H * scale),
                               bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                               colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    rep.size = NSSize(width: W, height: H)
    let ns = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = ns
    let ctx = ns.cgContext
    ctx.translateBy(x: 0, y: H)
    ctx.scaleBy(x: 1, y: -1)
    // Flip text back so AppKit string drawing is upright.
    NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: true)
    draw(ctx)
    NSGraphicsContext.restoreGraphicsState()
    return rep.representation(using: .png, properties: [:])!
}

func font(_ size: CGFloat, _ weight: NSFont.Weight, design: NSFontDescriptor.SystemDesign = .default) -> NSFont {
    let base = NSFont.systemFont(ofSize: size, weight: weight)
    return NSFont(descriptor: base.fontDescriptor.withDesign(design) ?? base.fontDescriptor, size: size) ?? base
}

func label(_ s: String, _ f: NSFont, _ color: NSColor, centerX: CGFloat, y: CGFloat, tracking: CGFloat = 0) {
    let str = NSAttributedString(string: s, attributes: [.font: f, .foregroundColor: color, .kern: tracking])
    str.draw(at: CGPoint(x: centerX - str.size().width / 2, y: y))
}

/// Film grain matching the iPhone app's trackpad: a fixed seed, squared so
/// most specks are faint.
func grain(_ ctx: CGContext, scale: CGFloat, opacity: CGFloat) {
    // Full strength over the designed area, fading out past it so a larger
    // (tiled) window shows no edge, and the image stays small.
    let gw: CGFloat = 860, gh: CGFloat = 560
    let w = Int(gw * scale), h = Int(gh * scale)
    func fade(_ v: CGFloat, _ from: CGFloat, _ to: CGFloat) -> CGFloat {
        let t = min(max((v - from) / (to - from), 0), 1)
        return 1 - t * t * (3 - 2 * t)
    }
    var seed: UInt32 = 327
    var bytes = [UInt8](repeating: 0, count: w * h)
    for y in 0..<h {
        let fy = fade(CGFloat(y) / scale, 420, gh)
        for x in 0..<w {
            seed = seed &* 1664525 &+ 1013904223
            let v = Double(seed >> 24) / 255
            bytes[y * w + x] = UInt8(v * v * 255 * Double(fy * fade(CGFloat(x) / scale, 660, gw)))
        }
    }
    let image = CGImage(width: w, height: h, bitsPerComponent: 8, bitsPerPixel: 8, bytesPerRow: w,
                        space: CGColorSpaceCreateDeviceGray(), bitmapInfo: [],
                        provider: CGDataProvider(data: Data(bytes) as CFData)!, decode: nil,
                        shouldInterpolate: false, intent: .defaultIntent)!
    ctx.saveGState()
    ctx.setAlpha(opacity)
    ctx.setBlendMode(.screen)
    // The context is flipped; draw the image flipped back so the fade sits
    // at the right and bottom.
    ctx.translateBy(x: 0, y: gh)
    ctx.scaleBy(x: 1, y: -1)
    ctx.draw(image, in: CGRect(x: 0, y: 0, width: gw, height: gh))
    ctx.restoreGState()
}
/// The drag path, stroked in the app's blue: icy at Glide, deep at the end.
func arrow(_ ctx: CGContext) {
    let from = CGPoint(x: glideCenter.x + 78, y: glideCenter.y - 6)
    let to = CGPoint(x: appsCenter.x - 82, y: appsCenter.y - 6)
    let control = CGPoint(x: (from.x + to.x) / 2, y: glideCenter.y - 46)
    let path = CGMutablePath()
    let t: CGFloat = 0.95
    let c1 = CGPoint(x: from.x + t * (control.x - from.x), y: from.y + t * (control.y - from.y))
    let end = CGPoint(x: pow(1 - t, 2) * from.x + 2 * (1 - t) * t * control.x + t * t * to.x,
                      y: pow(1 - t, 2) * from.y + 2 * (1 - t) * t * control.y + t * t * to.y)
    path.move(to: from)
    path.addQuadCurve(to: end, control: c1)
    let angle = atan2(to.y - control.y, to.x - control.x)
    let len: CGFloat = 11, spread: CGFloat = 0.52
    path.move(to: CGPoint(x: to.x - len * cos(angle - spread), y: to.y - len * sin(angle - spread)))
    path.addLine(to: to)
    path.addLine(to: CGPoint(x: to.x - len * cos(angle + spread), y: to.y - len * sin(angle + spread)))

    ctx.saveGState()
    ctx.addPath(path.copy(strokingWithWidth: 2.5, lineCap: .round, lineJoin: .round, miterLimit: 4))
    ctx.clip()
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB),
                       colors: [rgb(0x6ED1FF).cgColor, rgb(0x2452FF).cgColor] as CFArray, locations: [0, 1])!
    ctx.drawLinearGradient(g, start: from, end: to, options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
    ctx.restoreGState()
}

func fill(_ ctx: CGContext) {
    // The iPhone app's background, top to bottom.
    let g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB),
                       colors: [NSColor(white: 0.093, alpha: 1).cgColor, NSColor(white: 0.04, alpha: 1).cgColor] as CFArray,
                       locations: [0, 1])!
    ctx.drawLinearGradient(g, start: .zero, end: CGPoint(x: 0, y: H), options: [.drawsAfterEndLocation])
}

var currentScale: CGFloat = 1

func drawBackground(_ ctx: CGContext) {
    fill(ctx)
    grain(ctx, scale: currentScale, opacity: 0.05)
    arrow(ctx)
    label("Glide", font(24, .semibold), NSColor(white: 1, alpha: 0.96), centerX: W / 2, y: 40)
    label("Your iPhone, now a trackpad.", font(13, .regular), NSColor(white: 1, alpha: 0.56),
          centerX: W / 2, y: 72)
    label("Drag Glide into Applications", font(12, .medium), NSColor(white: 1, alpha: 0.4),
          centerX: W / 2, y: 348)
}

let args = CommandLine.arguments
guard args.count >= 2 else { print("usage: dmg_background.swift <out-dir> [preview <Glide.app>]"); exit(1) }
let out = URL(fileURLWithPath: args[1])
try FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
currentScale = 1
try render(scale: 1, drawBackground).write(to: out.appendingPathComponent("background.png"))
currentScale = 2
try render(scale: 2, drawBackground).write(to: out.appendingPathComponent("background@2x.png"))

if args.count >= 4, args[2] == "preview" {
    let glide = NSWorkspace.shared.icon(forFile: args[3])
    let apps = NSWorkspace.shared.icon(forFile: "/Applications")
    let png = render(scale: 2, width: W, height: H) { ctx in
        drawBackground(ctx)
        for (icon, c, name) in [(glide, glideCenter, "Glide"), (apps, appsCenter, "Applications")] {
            icon.draw(in: CGRect(x: c.x - iconSize / 2, y: c.y - iconSize / 2, width: iconSize, height: iconSize),
                      from: .zero, operation: .sourceOver, fraction: 1, respectFlipped: true, hints: nil)
            label(name, font(13, .regular), .white, centerX: c.x, y: c.y + iconSize / 2 + 4)
        }
    }
    try png.write(to: out.appendingPathComponent("preview.png"))
}
print("wrote \(out.path)")
