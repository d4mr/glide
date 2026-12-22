//
//  TouchFieldView.swift
//  Glide (iOS remote)
//
//  Metal-backed reactive dot-matrix surface for the trackpad. Runs at up to
//  120 Hz via CAMetalDisplayLink while fingers or ripples are active, renders
//  in extended dynamic range (rgba16Float), and pauses completely at rest.
//

import Metal
import QuartzCore
import UIKit

final class TouchFieldView: UIView {
    private nonisolated static let pixelFormat: MTLPixelFormat = .rgba16Float

    private struct Pipelines: Sendable {
        let device: MTLDevice
        let update: MTLComputePipelineState
        let render: MTLRenderPipelineState
    }

    // Compile once, off the input thread, including on Xcode installations
    // without the optional offline Metal toolchain.
    private static let program = Task.detached { () throws -> Pipelines in
        guard let device = MTLCreateSystemDefaultDevice(),
              let url = Bundle.main.url(forResource: "TouchField", withExtension: "msl") else {
            throw CocoaError(.fileNoSuchFile)
        }
        let source = try String(contentsOf: url, encoding: .utf8)
        let library = try device.makeLibrary(source: source, options: nil)
        guard let updateFn = library.makeFunction(name: "updateDots"),
              let vertexFn = library.makeFunction(name: "dotVertex"),
              let fragmentFn = library.makeFunction(name: "dotFragment") else {
            throw CocoaError(.fileReadCorruptFile)
        }

        let update = try device.makeComputePipelineState(function: updateFn)

        let descriptor = MTLRenderPipelineDescriptor()
        descriptor.label = "TouchField Dots"
        descriptor.vertexFunction = vertexFn
        descriptor.fragmentFunction = fragmentFn
        let attachment = descriptor.colorAttachments[0]!
        attachment.pixelFormat = pixelFormat
        attachment.isBlendingEnabled = true
        attachment.sourceRGBBlendFactor = .one
        attachment.destinationRGBBlendFactor = .one
        attachment.sourceAlphaBlendFactor = .one
        attachment.destinationAlphaBlendFactor = .oneMinusSourceAlpha
        let render = try device.makeRenderPipelineState(descriptor: descriptor)

        return Pipelines(device: device, update: update, render: render)
    }

    override class var layerClass: AnyClass { CAMetalLayer.self }

    private var metalLayer: CAMetalLayer { layer as! CAMetalLayer }

    /// Corner radius of the enclosing glass panel in UIKit points so the dot
    /// grid curves cleanly inside the rim.
    var panelCornerRadius: CGFloat = 28

    private let field = TouchField(geometry: FieldGeometry(size: SIMD2(60, 90)))
    private var pipelines: Pipelines?
    private var commandQueue: MTLCommandQueue?
    private var dotBuffer: MTLBuffer?
    private var dotCount = 0
    private var lastGridSize: CGSize = .zero

    private var fingerStates = [FieldFingerState](repeating: FieldFingerState(), count: TouchField.maximumFingers)
    private var rippleStates = [FieldRippleState](repeating: FieldRippleState(), count: TouchField.maximumRipples)
    private let renderPassDescriptor = MTLRenderPassDescriptor()

    private var displayLink: CAMetalDisplayLink?
    private var isLinkAttached = false
    private var lastFrameTime: TimeInterval?
    private var reduceMotion = UIAccessibility.isReduceMotionEnabled

    private var touchIDs: [ObjectIdentifier: Int] = [:]
    private var nextTouchID = 1

    override init(frame: CGRect) {
        super.init(frame: frame)
        isUserInteractionEnabled = false
        isOpaque = false
        backgroundColor = .clear

        configureLayer()

        renderPassDescriptor.colorAttachments[0].loadAction = .clear
        renderPassDescriptor.colorAttachments[0].storeAction = .store
        renderPassDescriptor.colorAttachments[0].clearColor = MTLClearColor(red: 0, green: 0, blue: 0, alpha: 0)

        NotificationCenter.default.addObserver(
            self, selector: #selector(motionChanged),
            name: UIAccessibility.reduceMotionStatusDidChangeNotification, object: nil
        )
        NotificationCenter.default.addObserver(
            self, selector: #selector(didReturnToForeground),
            name: UIApplication.willEnterForegroundNotification, object: nil
        )

        Task { [weak self] in
            do {
                let compiled = try await Self.program.value
                self?.attach(pipelines: compiled)
            } catch {
                NSLog("Glide TouchField Metal unavailable: %@", String(describing: error))
            }
        }
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError() }

    deinit {
        NotificationCenter.default.removeObserver(self)
    }

    // MARK: - Touch input

    /// Forward all currently active touches in this view's coordinate space.
    func ingest(touches: [UITouch], at timestamp: TimeInterval) {
        let ppm = pointsPerMillimeter
        var activeKeys = Set<ObjectIdentifier>()
        activeKeys.reserveCapacity(touches.count)

        let contacts: [FieldContact] = touches.map { touch in
            let key = ObjectIdentifier(touch)
            activeKeys.insert(key)
            let id: Int
            if let existing = touchIDs[key] {
                id = existing
            } else {
                id = nextTouchID
                nextTouchID &+= 1
                touchIDs[key] = id
            }

            let location = touch.location(in: self)
            let position = SIMD2<Float>(Float(location.x) / ppm, Float(location.y) / ppm)
            let size: Float
            if touch.majorRadius > 0 {
                size = Float(min(max(touch.majorRadius / 26.0, 0.35), 2.0))
            } else {
                size = 1.0
            }
            return FieldContact(identifier: id, position: position, size: size, isTouching: true)
        }

        if touchIDs.count != activeKeys.count {
            touchIDs = touchIDs.filter { activeKeys.contains($0.key) }
        }

        field.ingest(contacts, at: timestamp)
        wake()
    }

    /// Feed contacts directly, in fractions of this view's size.
    /// Drives the scripted captures (see DemoReel).
    func ingest(scripted points: [(id: Int, x: Double, y: Double)], at timestamp: TimeInterval) {
        let size = SIMD2<Float>(Float(bounds.width), Float(bounds.height)) / pointsPerMillimeter
        field.ingest(points.map {
            FieldContact(identifier: -$0.id - 1, position: SIMD2(Float($0.x), Float($0.y)) * size)
        }, at: timestamp)
        wake()
    }

    /// Clear all active touches without emitting tap ripples.
    func cancelTouches(at timestamp: TimeInterval) {
        touchIDs.removeAll()
        field.cancelAll(at: timestamp)
        wake()
    }

    // MARK: - Layout & lifecycle

    override func layoutSubviews() {
        super.layoutSubviews()
        updateDrawableAndGrid()
    }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        if window == nil {
            tearDownDisplayLink()
        } else {
            updateDrawableAndGrid()
            wake()
        }
    }

    @objc private func motionChanged() {
        reduceMotion = UIAccessibility.isReduceMotionEnabled
        wake()
    }

    @objc private func didReturnToForeground() {
        wake()
    }

    // MARK: - Metal setup

    private var pointsPerMillimeter: Float {
        traitCollection.userInterfaceIdiom == .pad ? 5.2 : 6.0
    }

    private func configureLayer() {
        metalLayer.pixelFormat = Self.pixelFormat
        metalLayer.colorspace = CGColorSpace(name: CGColorSpace.extendedSRGB)
        metalLayer.wantsExtendedDynamicRangeContent = true
        metalLayer.isOpaque = false
        metalLayer.backgroundColor = UIColor.clear.cgColor
    }

    private func attach(pipelines: Pipelines) {
        self.pipelines = pipelines
        self.commandQueue = pipelines.device.makeCommandQueue()
        metalLayer.device = pipelines.device
        rebuildDots()
        wake()
    }

    private func updateDrawableAndGrid() {
        let scale = window?.screen.scale ?? max(traitCollection.displayScale, 1)
        metalLayer.contentsScale = scale
        let drawableWidth = (bounds.width * scale).rounded()
        let drawableHeight = (bounds.height * scale).rounded()
        if metalLayer.drawableSize.width != drawableWidth || metalLayer.drawableSize.height != drawableHeight {
            metalLayer.drawableSize = CGSize(width: drawableWidth, height: drawableHeight)
        }

        let quantized = CGSize(
            width: (bounds.width * 2).rounded() / 2,
            height: (bounds.height * 2).rounded() / 2
        )
        guard quantized.width > 0, quantized.height > 0, quantized != lastGridSize else { return }
        lastGridSize = quantized

        let ppm = pointsPerMillimeter
        let geometry = FieldGeometry(
            size: SIMD2(Float(bounds.width) / ppm, Float(bounds.height) / ppm),
            cornerRadius: Float(panelCornerRadius) / ppm
        )
        field.resize(geometry: geometry)
        rebuildDots()
        wake()
    }

    private func rebuildDots() {
        guard let device = pipelines?.device else { return }
        let dots = field.geometry.restPositions().map { FieldDot(rest: $0) }
        dotCount = dots.count
        guard !dots.isEmpty else {
            dotBuffer = nil
            return
        }
        let length = MemoryLayout<FieldDot>.stride * dots.count
        dotBuffer = device.makeBuffer(bytes: dots, length: length, options: .storageModeShared)
        dotBuffer?.label = "TouchField Dots"
        lastFrameTime = nil
    }

    // MARK: - Display link

    private func ensureDisplayLink() {
        guard displayLink == nil, window != nil, pipelines != nil else { return }
        let link = CAMetalDisplayLink(metalLayer: metalLayer)
        link.delegate = self
        link.preferredFrameLatency = 1
        let maxFPS = Float(window?.screen.maximumFramesPerSecond ?? 120)
        link.preferredFrameRateRange = CAFrameRateRange(minimum: 30, maximum: maxFPS, preferred: maxFPS)
        link.isPaused = true
        displayLink = link
    }

    private func wake() {
        guard window != nil, pipelines != nil, dotCount > 0 else { return }
        ensureDisplayLink()
        guard let displayLink else { return }
        if !isLinkAttached {
            displayLink.add(to: .main, forMode: .common)
            isLinkAttached = true
        }
        if displayLink.isPaused {
            displayLink.isPaused = false
        }
    }

    private func pauseDisplayLink() {
        guard let displayLink else { return }
        displayLink.isPaused = true
        if isLinkAttached {
            displayLink.remove(from: .main, forMode: .common)
            isLinkAttached = false
        }
        lastFrameTime = nil
    }

    private func tearDownDisplayLink() {
        displayLink?.invalidate()
        displayLink = nil
        isLinkAttached = false
        lastFrameTime = nil
    }

    // MARK: - Frame rendering

    private func render(_ drawable: CAMetalDrawable) {
        guard let pipelines, let commandQueue, let dotBuffer, dotCount > 0,
              bounds.width > 0, bounds.height > 0,
              let commandBuffer = commandQueue.makeCommandBuffer() else {
            return
        }

        let now = ProcessInfo.processInfo.systemUptime
        let deltaTime = Float(min(max(now - (lastFrameTime ?? now), 0), 1.0 / 30.0))
        lastFrameTime = now

        let counts = field.encodeState(at: now, fingers: &fingerStates, ripples: &rippleStates)
        var uniforms = FieldUniforms(
            viewportSize: SIMD2(Float(bounds.width), Float(bounds.height)),
            pixelsPerPoint: Float(metalLayer.contentsScale),
            pointsPerMillimeter: pointsPerMillimeter,
            deltaTime: deltaTime,
            riseRate: 1 - exp(-deltaTime / 0.04),
            fallRate: 1 - exp(-deltaTime / 0.55),
            substeps: UInt32(max(1, (deltaTime * 240).rounded(.up))),
            fingerCount: UInt32(counts.fingerCount),
            rippleCount: UInt32(counts.rippleCount),
            reduceMotion: reduceMotion ? 1 : 0,
            dotCount: UInt32(dotCount)
        )

        if let compute = commandBuffer.makeComputeCommandEncoder() {
            compute.label = "Update TouchField Dots"
            compute.setComputePipelineState(pipelines.update)
            compute.setBuffer(dotBuffer, offset: 0, index: 0)
            compute.setBytes(&uniforms, length: MemoryLayout<FieldUniforms>.stride, index: 1)
            compute.setBytes(fingerStates, length: MemoryLayout<FieldFingerState>.stride * fingerStates.count, index: 2)
            compute.setBytes(rippleStates, length: MemoryLayout<FieldRippleState>.stride * rippleStates.count, index: 3)
            let groupWidth = max(1, pipelines.update.threadExecutionWidth)
            let groupCount = (dotCount + groupWidth - 1) / groupWidth
            compute.dispatchThreadgroups(
                MTLSize(width: groupCount, height: 1, depth: 1),
                threadsPerThreadgroup: MTLSize(width: groupWidth, height: 1, depth: 1)
            )
            compute.endEncoding()
        }

        renderPassDescriptor.colorAttachments[0].texture = drawable.texture
        if let encoder = commandBuffer.makeRenderCommandEncoder(descriptor: renderPassDescriptor) {
            encoder.label = "Draw TouchField Dots"
            encoder.setRenderPipelineState(pipelines.render)
            encoder.setVertexBuffer(dotBuffer, offset: 0, index: 0)
            encoder.setVertexBytes(&uniforms, length: MemoryLayout<FieldUniforms>.stride, index: 1)
            encoder.drawPrimitives(type: .triangleStrip, vertexStart: 0, vertexCount: 4, instanceCount: dotCount)
            encoder.endEncoding()
        }
        renderPassDescriptor.colorAttachments[0].texture = nil

        commandBuffer.present(drawable)
        commandBuffer.commit()

        if !field.isAnimating(at: now) {
            pauseDisplayLink()
        }
    }
}

extension TouchFieldView: @preconcurrency CAMetalDisplayLinkDelegate {
    func metalDisplayLink(_ link: CAMetalDisplayLink, needsUpdate update: CAMetalDisplayLink.Update) {
        render(update.drawable)
    }
}
