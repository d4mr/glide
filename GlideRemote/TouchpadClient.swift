//
//  TouchpadClient.swift
//  Glide (iOS remote)
//
//  Browses for Glide hosts via Bonjour and keeps one connection to a Mac,
//  made of two channels (see GlideProtocol.swift):
//    • control, TLS over TCP: hello/welcome, clicks, keys, text, media
//    • motion, DTLS over UDP: moves and scrolls, fire-and-forget
//  Sends never wait on I/O; movement is the hot path.
//
//  Reconnects on its own: to the last Mac on launch, when the app comes back
//  to the foreground, and when the link drops, until the user disconnects.
//

import Foundation
import Network
import Combine
import UIKit

/// A discovered Mac the user can connect to.
struct GlideHost: Identifiable, Hashable {
    let id: String          // the Bonjour service name
    let name: String
    let endpoint: NWEndpoint
    /// Reached directly over peer-to-peer Wi-Fi, with no shared network.
    var nearby = false
}

@MainActor
final class TouchpadClient: ObservableObject {

    enum Connection: Equatable {
        case disconnected
        case connecting(String)
        case connected(String)
        case failed(String)
    }

    @Published private(set) var hosts: [GlideHost] = []
    @Published private(set) var connection: Connection = .disconnected
    /// True while the browser is scanning so the UI can show a spinner.
    @Published private(set) var isScanning = false
    /// Set when discovery can't run, most often because Local Network access
    /// is off for Glide in Settings.
    @Published private(set) var browseProblem: String?

    /// Exploring the app without a Mac: input drives `demo`, a pretend Mac
    /// drawn on the phone, and nothing touches the network.
    @Published private(set) var isDemo = false
    let demo = DemoMac()
    private var disconnectedBeforeDemo = false

    /// What the Mac says it's playing. Nil until it answers, or if it can't
    /// tell (an older Glide, or a macOS that won't say).
    @Published private(set) var nowPlaying: GlideNowPlaying?
    /// On while the Remote tab is showing; the Mac only looks then.
    var watchesMedia = false {
        didSet { if watchesMedia != oldValue, isConnected { askForMedia() } }
    }

    private func askForMedia() {
        if isDemo { nowPlaying = demo.nowPlaying; return }
        control?.send(content: GlideMessage.watchMedia(watchesMedia).wire, completion: .idempotent)
    }

    private var browser: NWBrowser?
    private var nearbyBrowser: NWBrowser?
    private var nearbyStart: Task<Void, Never>?
    private var found: [GlideHost] = []
    private var foundNearby: [GlideHost] = []
    private var control: NWConnection?
    private var motion: NWConnection?
    private var motionReady = false
    /// Session id and count of early motion datagrams prefixed with `.bind`,
    /// so losing the standalone bind datagram on Wi-Fi doesn't stall UDP.
    private var bindSession: UInt8 = 0
    private var bindPrefixesRemaining = 0
    private var decoder = GlideFrameDecoder()
    private var moveQuantizer = MotionQuantizer()
    private var scrollQuantizer = MotionQuantizer()
    private let queue = DispatchQueue(label: "glide.client", qos: .userInteractive)
    private let deviceName = UIDevice.current.name
    private var pendingPasscode = ""
    private var currentHost: GlideHost?
    private var connectTimeout: Task<Void, Never>?
    private var heartbeatTask: Task<Void, Never>?

    // Auto-reconnect.
    private var userDisconnected = false
    private var isAutoAttempt = false
    private var autoAttempts = 0
    private var retryTask: Task<Void, Never>?

    private let passcodeKey = "glide.lastPasscode"
    private let hostKey = "glide.lastHost"

    /// The last pairing code that connected successfully, pre-filled next time.
    var rememberedPasscode: String {
        UserDefaults.standard.string(forKey: passcodeKey) ?? ""
    }
    /// The remembered code only when pairing with the same Mac, so tapping a
    /// different Mac starts with a blank field.
    func rememberedPasscode(for host: GlideHost) -> String {
        host.name == rememberedHost ? rememberedPasscode : ""
    }
    private var rememberedHost: String? {
        UserDefaults.standard.string(forKey: hostKey)
    }

    var isConnected: Bool {
        if case .connected = connection { return true }
        return false
    }

    // MARK: - Discovery

    func startBrowsing() {
        guard browser == nil else { return }
        let browser = NWBrowser(for: .bonjour(type: GlideService.type, domain: nil), using: NWParameters())
        browser.stateUpdateHandler = { [weak self] state in
            Task { @MainActor in
                switch state {
                case .ready:
                    self?.isScanning = true
                    self?.browseProblem = nil
                case let .waiting(error), let .failed(error):
                    self?.isScanning = false
                    if case let .dns(code) = error, code == -65570 {   // kDNSServiceErr_PolicyDenied
                        self?.browseProblem = "Glide needs Local Network access to find your Mac."
                    } else {
                        self?.browseProblem = "Can’t search the network: \(error.localizedDescription)"
                    }
                    // A browser that started before Local Network access was
                    // granted doesn't always recover, so start a fresh one.
                    self?.restartBrowsingSoon()
                default:
                    break
                }
            }
        }
        browser.browseResultsChangedHandler = { [weak self] results, _ in
            Task { @MainActor in
                guard let self, self.browser === browser else { return }
                self.found = Self.hosts(in: results, nearby: false)
                self.updateHosts()
            }
        }
        browser.start(queue: queue)
        self.browser = browser
        isScanning = true

        // Give the shared network a head start, then also look for Macs that
        // are close by but not on it.
        nearbyStart = Task { [weak self] in
            try? await Task.sleep(nanoseconds: 2_000_000_000)
            guard let self, !Task.isCancelled else { return }
            self.startBrowsingNearby()
        }
    }

    private func startBrowsingNearby() {
        guard nearbyBrowser == nil, !isConnected else { return }
        let params = NWParameters()
        params.includePeerToPeer = true
        let browser = NWBrowser(for: .bonjour(type: GlideService.nearbyType, domain: nil), using: params)
        browser.browseResultsChangedHandler = { [weak self] results, _ in
            Task { @MainActor in
                guard let self, self.nearbyBrowser === browser else { return }
                self.foundNearby = Self.hosts(in: results, nearby: true)
                self.updateHosts()
            }
        }
        browser.start(queue: queue)
        nearbyBrowser = browser
    }

    private var browseRestart: Task<Void, Never>?

    private func restartBrowsingSoon() {
        browseRestart?.cancel()
        browseRestart = Task { [weak self] in
            try? await Task.sleep(nanoseconds: 2_000_000_000)
            guard let self, !Task.isCancelled, !self.isConnected else { return }
            self.restartBrowsing()
        }
    }

    /// Throws away the current browser and starts a new one.
    func restartBrowsing() {
        stopBrowsing()
        startBrowsing()
    }

    /// Browsing nearby keeps the radio hopping channels, which adds latency
    /// spikes to Wi-Fi traffic, so it only runs while we're looking for a Mac.
    /// What was found is forgotten: by the next search the network may differ.
    func stopBrowsing() {
        nearbyStart?.cancel()
        browser?.cancel()
        browser = nil
        nearbyBrowser?.cancel()
        nearbyBrowser = nil
        found = []
        foundNearby = []
        hosts = []
        isScanning = false
    }

    private static func hosts(in results: Set<NWBrowser.Result>, nearby: Bool) -> [GlideHost] {
        results.compactMap { result in
            guard case let .service(name, _, _, _) = result.endpoint else { return nil }
            return GlideHost(id: name, name: name, endpoint: result.endpoint, nearby: nearby)
        }
    }

    /// One row per Mac, over the shared network whenever that reaches it.
    private func updateHosts() {
        #if DEBUG
        if LaunchFlags.sampleHosts {
            hosts = ["MacBook Pro", "Mac mini"].map {
                GlideHost(id: $0, name: $0, endpoint: .service(name: $0, type: GlideService.type, domain: "local.", interface: nil))
            }
            return
        }
        #endif
        let names = Set(found.map(\.name))
        hosts = (found + foundNearby.filter { !names.contains($0.name) })
            .sorted { $0.name.localizedCaseInsensitiveCompare($1.name) == .orderedAscending }
        autoConnectIfPossible()
    }

    // MARK: - Auto-reconnect

    /// Call when the app becomes active: try the last Mac again.
    func resume() {
        retryTask?.cancel()
        autoAttempts = 0
        if !userDisconnected, rememberedHost != nil, !isConnected {
            if case .connecting = connection { return }
            connection = .disconnected
        }
        guard !isConnected else { return }
        // Nothing found yet: the old browser may be stuck, so start over.
        if hosts.isEmpty { restartBrowsing() } else { startBrowsing() }
        autoConnectIfPossible()
    }

    private func autoConnectIfPossible() {
        guard !userDisconnected, connection == .disconnected,
              let name = rememberedHost, rememberedPasscode.count == 6,
              let host = hosts.first(where: { $0.name == name }),
              autoAttempts < 4 else { return }
        autoAttempts += 1
        connect(to: host, passcode: rememberedPasscode, auto: true)
    }

    private func scheduleReconnect() {
        guard !userDisconnected, rememberedHost != nil else { return }
        retryTask?.cancel()
        retryTask = Task { [weak self] in
            try? await Task.sleep(nanoseconds: 1_000_000_000)
            guard let self, !Task.isCancelled else { return }
            self.startBrowsing()
            self.autoConnectIfPossible()
        }
    }

    // MARK: - Connection

    func connect(to host: GlideHost, passcode: String, auto: Bool = false) {
        tearDown()
        userDisconnected = false
        isAutoAttempt = auto
        if !auto { autoAttempts = 0 }
        connection = .connecting(host.name)
        pendingPasscode = passcode
        currentHost = host

        let conn = NWConnection(to: host.endpoint, using: GlideSecurity.parameters(passcode: passcode, nearby: host.nearby))
        conn.stateUpdateHandler = { [weak self] state in
            Task { @MainActor in self?.handleControlState(state, conn: conn) }
        }
        conn.start(queue: queue)
        control = conn
        receiveControl(on: conn)

        // A wrong code makes the TLS handshake hang rather than fail cleanly,
        // so bound the attempt and surface a clear error. Setting up a direct
        // link takes the radios a little longer.
        connectTimeout?.cancel()
        connectTimeout = Task { [weak self] in
            try? await Task.sleep(nanoseconds: host.nearby ? 10_000_000_000 : 5_000_000_000)
            guard let self, !Task.isCancelled, self.control === conn else { return }
            if case .connecting = self.connection { self.connectionFailed() }
        }
    }

    func startDemo() {
        disconnectedBeforeDemo = userDisconnected
        userDisconnected = true   // don't reconnect underneath the demo
        retryTask?.cancel()
        browseRestart?.cancel()
        tearDown()
        stopBrowsing()
        demo.reset()
        isDemo = true
        connection = .connected("Demo Mac")
        nowPlaying = demo.nowPlaying
    }

    func disconnect() {
        userDisconnected = isDemo ? disconnectedBeforeDemo : true
        isDemo = false
        retryTask?.cancel()
        tearDown()
        connection = .disconnected
        startBrowsing()
    }

    private func tearDown() {
        connectTimeout?.cancel()
        heartbeatTask?.cancel(); heartbeatTask = nil
        control?.cancel(); control = nil
        motion?.cancel(); motion = nil
        motionReady = false
        nowPlaying = nil
        bindSession = 0
        bindPrefixesRemaining = 0
        pendingMotion.removeAll(keepingCapacity: true)
        decoder = GlideFrameDecoder()
        moveQuantizer.reset()
        scrollQuantizer.reset()
    }

    private func connectionFailed() {
        tearDown()
        if isAutoAttempt {
            // Quietly fall back to the list; the next foreground retries.
            connection = .disconnected
            scheduleReconnectIfAttemptsLeft()
        } else {
            connection = .failed("Couldn’t connect. Check the code and try again.")
        }
    }

    private func scheduleReconnectIfAttemptsLeft() {
        if autoAttempts < 4 { scheduleReconnect() }
    }

    private func handleControlState(_ state: NWConnection.State, conn: NWConnection) {
        guard conn === control else { return }   // a stale connection
        switch state {
        case .ready:
            connectTimeout?.cancel()
            send(.hello(name: deviceName, version: GlideService.protocolVersion))
        case .failed, .cancelled:
            linkLost()
        default:
            break
        }
    }

    /// The control link went away, whether while connecting or after.
    private func linkLost() {
        if case .connected = connection {
            tearDown()
            connection = .disconnected
            autoAttempts = 0
            scheduleReconnect()
        } else if case .connecting = connection {
            connectionFailed()
        }
    }

    private func didConnect(hostName: String, session: UInt8, motionPort: UInt16) {
        guard let host = currentHost else { return }
        connection = .connected(host.name)
        autoAttempts = 0
        UserDefaults.standard.set(pendingPasscode, forKey: passcodeKey)
        UserDefaults.standard.set(host.name, forKey: hostKey)
        if host.nearby { keepNearbyAwake() } else { stopBrowsing() }
        Haptics.connected()
        if watchesMedia { askForMedia() }
        openMotionChannel(session: session, port: motionPort)
    }

    /// iOS lets peer-to-peer Wi-Fi sleep when nothing needs it, and the Mac
    /// then can't reach us: the link used to drop 10 s after the last touch.
    /// Browsing holds the radio on, and the traffic keeps it attentive. The
    /// Mac ignores a `bind` for a session it already knows.
    private func keepNearbyAwake() {
        nearbyStart?.cancel()
        browser?.cancel()
        browser = nil
        found = []
        isScanning = false
        heartbeatTask?.cancel()
        heartbeatTask = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(nanoseconds: 100_000_000)
                guard let self, !Task.isCancelled else { return }
                if self.motionReady {
                    self.motion?.send(content: GlideMessage.bind(session: self.bindSession).wire, completion: .idempotent)
                }
            }
        }
    }

    private nonisolated func receiveControl(on conn: NWConnection) {
        conn.receive(minimumIncompleteLength: 1, maximumLength: 8 * 1024) { [weak self] data, _, isComplete, error in
            guard let self else { return }
            if let data, !data.isEmpty {
                Task { @MainActor in
                    guard conn === self.control else { return }
                    self.decoder.append(data)
                    while let message = self.decoder.next() {
                        if case let .welcome(name, session, port) = message {
                            self.didConnect(hostName: name, session: session, motionPort: port)
                        } else if case let .nowPlaying(state) = message {
                            self.nowPlaying = state
                        }
                    }
                }
            }
            if isComplete || error != nil {
                Task { @MainActor in
                    guard conn === self.control else { return }
                    self.linkLost()
                }
                return
            }
            self.receiveControl(on: conn)
        }
    }

    // MARK: - Motion channel

    /// Opens the DTLS/UDP channel to the same Mac the control link reached.
    /// Until it's up (or if it never comes up), motion rides the TCP link.
    private func openMotionChannel(session: UInt8, port: UInt16) {
        guard port != 0,
              let path = control?.currentPath,
              case let .hostPort(host, _)? = path.remoteEndpoint,
              let udpPort = NWEndpoint.Port(rawValue: port) else { return }

        // Same address the control link resolved to (a link-local address
        // keeps its interface scope), so both channels share one route.
        let params = GlideSecurity.motionParameters(passcode: pendingPasscode, nearby: currentHost?.nearby ?? false)
        let conn = NWConnection(to: .hostPort(host: host, port: udpPort), using: params)
        conn.stateUpdateHandler = { [weak self] state in
            Task { @MainActor in
                guard let self, conn === self.motion else { return }
                switch state {
                case .ready:
                    conn.send(content: GlideMessage.bind(session: session).wire, completion: .idempotent)
                    self.bindSession = session
                    self.bindPrefixesRemaining = 5
                    self.motionReady = true
                case .failed, .cancelled:
                    self.motionReady = false
                    self.bindPrefixesRemaining = 0
                default:
                    break
                }
            }
        }
        conn.start(queue: queue)
        motion = conn
    }

    // MARK: - Sending

    /// Fire-and-forget send. Movement happens up to 120 times a second, so we
    /// never await completion here.
    func send(_ message: GlideMessage) {
        if isDemo {
            demo.handle(message)
            if case .media = message { nowPlaying = demo.nowPlaying }
            return
        }
        switch message {
        case let .move(dx, dy, t):
            guard let (x, y) = moveQuantizer.quantize(dx: dx, dy: dy) else { return }
            sendMotion(.move(dx: x, dy: y, t: t))
        case let .scroll(dx, dy, t):
            guard let (x, y) = scrollQuantizer.quantize(dx: dx, dy: dy) else { return }
            sendMotion(.scroll(dx: x, dy: y, t: t))
        case .touchDown, .scrollEnd, .mouseDown, .mouseUp:
            flushMotion()
            // Mirrored: UDP keeps it in step with the motion around it, TCP
            // guarantees it lands. The host ignores the second copy.
            if motionReady { motion?.send(content: message.wire, completion: .idempotent) }
            control?.send(content: message.wire, completion: .idempotent)
        case let .text(string):
            flushMotion()
            for chunk in GlideMessage.textMessages(string) {
                control?.send(content: chunk.wire, completion: .idempotent)
            }
        default:
            flushMotion()
            control?.send(content: message.wire, completion: .idempotent)
        }
    }

    /// Motion produced in one pass of the run loop (one touch frame) goes
    /// out as one datagram, flushed right after the touch handler returns.
    private var pendingMotion = Data()

    /// Queues motion; the touch surface sends each frame's worth with
    /// `flushMotion()` when it has handled the frame.
    private func sendMotion(_ message: GlideMessage) {
        message.encode(into: &pendingMotion)
    }

    /// Sends the motion queued so far as one packet, at the end of each
    /// touch frame.
    func flushMotion() {
        guard !pendingMotion.isEmpty else { return }
        if motionReady {
            if bindPrefixesRemaining > 0 {
                bindPrefixesRemaining -= 1
                var packet = Data(capacity: 2 + pendingMotion.count)
                GlideMessage.bind(session: bindSession).encode(into: &packet)
                packet.append(pendingMotion)
                motion?.send(content: packet, completion: .idempotent)
            } else {
                motion?.send(content: pendingMotion, completion: .idempotent)
            }
        } else {
            control?.send(content: pendingMotion, completion: .idempotent)
        }
        pendingMotion.removeAll(keepingCapacity: true)
    }
}
