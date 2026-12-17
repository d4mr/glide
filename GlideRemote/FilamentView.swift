import MetalKit
import SwiftUI

struct SearchField: UIViewRepresentable {
    func makeUIView(context: Context) -> FilamentView { FilamentView() }
    func updateUIView(_ view: FilamentView, context: Context) {}
}

/// Animated particle field shown while browsing for nearby Macs.
final class FilamentView: MTKView {
    private let start = CACurrentMediaTime()
    private var pipeline: MTLRenderPipelineState?
    private var queue: MTLCommandQueue?
    private var reduced = UIAccessibility.isReduceMotionEnabled

    // Compile once, off the input thread, including on Xcode installations
    // without the optional offline Metal toolchain.
    private static let program = Task.detached { () throws -> MTLRenderPipelineState in
        guard let device = MTLCreateSystemDefaultDevice(),
              let url = Bundle.main.url(forResource: "Filaments", withExtension: "msl") else {
            throw CocoaError(.fileNoSuchFile)
        }
        let source = try String(contentsOf: url, encoding: .utf8)
        let library = try device.makeLibrary(source: source, options: nil)
        let descriptor = MTLRenderPipelineDescriptor()
        descriptor.vertexFunction = library.makeFunction(name: "filament")
        descriptor.fragmentFunction = library.makeFunction(name: "spark")
        let color = descriptor.colorAttachments[0]!
        color.pixelFormat = .bgra8Unorm
        color.isBlendingEnabled = true
        color.destinationRGBBlendFactor = .one
        color.destinationAlphaBlendFactor = .one
        return try device.makeRenderPipelineState(descriptor: descriptor)
    }

    init() {
        super.init(frame: .zero, device: MTLCreateSystemDefaultDevice())
        isUserInteractionEnabled = false
        isOpaque = false
        backgroundColor = .clear
        clearColor = MTLClearColorMake(0, 0, 0, 0)
        isPaused = true
        preferredFramesPerSecond = 30
        NotificationCenter.default.addObserver(self, selector: #selector(motionChanged),
            name: UIAccessibility.reduceMotionStatusDidChangeNotification, object: nil)
        Task { [weak self] in
            do {
                let state = try await Self.program.value
                self?.pipeline = state
                self?.queue = state.device.makeCommandQueue()
                self?.resumeIfNeeded()
            } catch {
                NSLog("Glide Metal effects unavailable: %@", String(describing: error))
            }
        }
    }

    required init(coder: NSCoder) { fatalError() }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        resumeIfNeeded()
    }

    @objc private func motionChanged() {
        reduced = UIAccessibility.isReduceMotionEnabled
        resumeIfNeeded()
    }

    private func resumeIfNeeded() {
        isPaused = window == nil || pipeline == nil
    }

    override func draw(_ rect: CGRect) {
        guard let pipeline, bounds.width > 0, bounds.height > 0,
              let command = queue?.makeCommandBuffer(), let pass = currentRenderPassDescriptor,
              let drawable = currentDrawable, let encoder = command.makeRenderCommandEncoder(descriptor: pass)
        else { return }
        let now = CACurrentMediaTime()
        let elapsed = reduced ? 0 : Float(now - start)
        var frame = SIMD4(Float(bounds.width), Float(bounds.height),
                          Float(drawableSize.width / bounds.width), elapsed)
        encoder.setRenderPipelineState(pipeline)

        encoder.setVertexBytes(&frame, length: MemoryLayout.size(ofValue: frame), index: 0)
        encoder.drawPrimitives(type: .point, vertexStart: 0, vertexCount: 49152)
        encoder.endEncoding()
        command.present(drawable)
        command.commit()
        if reduced { isPaused = true }
    }
}
