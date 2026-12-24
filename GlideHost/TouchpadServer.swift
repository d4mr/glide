//
//  TouchpadServer.swift
//  Glide (macOS host)
//
//  Advertises a Bonjour service and accepts any number of remotes at once.
//  Each remote gets a control session (TLS/TCP, advertised over Bonjour) and
//  binds a motion channel (DTLS/UDP, on a second listener whose port is sent
//  in `welcome`). Every decoded message goes straight to the EventInjector.
//
//  A second pair of listeners takes phones that share no network with the Mac,
//  over peer-to-peer Wi-Fi. They run only when needed; see `updateNearby`.
//

import Foundation
import Network
import Combine
import ServiceManagement

/// One connected phone.
struct ConnectedRemote: Identifiable, Equatable {
    let id: UInt8
    var name: String
    var motionBound: Bool
    /// The jitter buffer's current delay, once motion has flowed.
    var smoothingMs: Int?
}

@MainActor
final class TouchpadServer: ObservableObject {

    enum State: Equatable {
        case idle
        case advertising
        case failed(String)
    }

    @Published private(set) var state: State = .idle
    @Published private(set) var remotes: [ConnectedRemote] = []
    /// Connections were turned away in the last minute after too many wrong codes.
    @Published private(set) var refusing = false
    /// Human-readable name advertised to remotes (the Mac's name by default).
    @Published var hostName: String = Host.current().localizedName ?? "Mac"
    /// Six-digit code a remote must enter to pair. Persisted so it's stable
    /// across launches (and quick reconnects), but regenerable on demand.
    @Published private(set) var passcode: String

    /// Acceleration boost: 1 = exact trackpad parity; 2 (default) makes up
    /// for the phone's smaller surface. Slow movement is the same at any value.
    @Published var sensitivity: Double { didSet { save(sensitivity, "glide.accelBoost"); pushSettings() } }
    @Published var scrollSpeed: Double { didSet { save(scrollSpeed, "glide.scrollSpeed"); pushSettings() } }
    @Published var naturalScrolling: Bool { didSet { save(naturalScrolling, "glide.naturalScrolling"); pushSettings() } }
    @Published var smoothing: Bool { didSet { save(smoothing, "glide.smoothing"); pushSettings() } }
    @Published private(set) var launchAtLogin = SMAppService.mainApp.status == .enabled

    private let passcodeKey = "glide.passcode"
    /// The input hot path: decoding, jitter buffer, acceleration, posting.
    private nonisolated let engine = MotionEngine()
    private var listener: NWListener?
    private var motionListener: NWListener?
    private let nowPlaying = NowPlayingReader()
    private var nearbyListener: NWListener?
    private var nearbyMotionListener: NWListener?
    private let pathMonitor = NWPathMonitor()
    /// Whether the Mac's own traffic goes over Wi-Fi. Assumed until known.
    private var usesWiFi = true
    /// Someone has Glide's menu open, or did within the last minute.
    private var menuInUse = false
    private var menuTimeout: Task<Void, Never>?
    private var smoothingTask: Task<Void, Never>?
    private var heartbeatTask: Task<Void, Never>?
    private var sessions: [UInt8: Session] = [:]
    private var wrongCodes = WrongCodeLimit()
    private var refusingTask: Task<Void, Never>?
    /// Held while any phone is connected: a menu-bar app with no windows
    /// is fair game for App Nap, which would coalesce its socket and timer
    /// wake-ups.
    private var activity: NSObjectProtocol?
    private var nextSessionID: UInt8 = 1
    private nonisolated var queue: DispatchQueue { engine.queue }

    /// Per-remote connection state.
    private final class Session {
        let id: UInt8
        let control: NWConnection
        let nearby: Bool
        var motion: NWConnection?
        var name = "iPhone"
        var greeted = false
        var watchesMedia = false
        /// Held until we know whether the code was right.
        var attempt: WrongCodeLimit.Try?
        init(id: UInt8, control: NWConnection, nearby: Bool, attempt: WrongCodeLimit.Try) {
            self.id = id; self.control = control; self.nearby = nearby; self.attempt = attempt
        }
    }

    init() {
        let defaults = UserDefaults.standard
        if let saved = defaults.string(forKey: passcodeKey), saved.count == 6 {
            passcode = saved
        } else {
            let code = GlideSecurity.generatePasscode()
            defaults.set(code, forKey: passcodeKey)
            passcode = code
        }
        sensitivity = defaults.object(forKey: "glide.accelBoost") as? Double ?? 2.0
        scrollSpeed = defaults.object(forKey: "glide.scrollSpeed") as? Double ?? 1.0
        naturalScrolling = defaults.object(forKey: "glide.naturalScrolling") as? Bool ?? true
        smoothing = defaults.object(forKey: "glide.smoothing") as? Bool ?? false
        engine.setOnHello { [weak self] id, name in
            Task { @MainActor in self?.greet(id, name: name) }
        }
        engine.setOnWatchMedia { [weak self] id, on in
            Task { @MainActor in self?.watchMedia(id, on) }
        }
        nowPlaying.onChange = { [weak self] state in
            guard let self else { return }
            for session in self.sessions.values where session.watchesMedia { self.report(state, to: session) }
        }
        pushSettings()
        pathMonitor.pathUpdateHandler = { [weak self] path in
            let wifi = path.status == .satisfied && path.usesInterfaceType(.wifi)
            Task { @MainActor in
                self?.usesWiFi = wifi
                self?.updateNearby()
            }
        }
        pathMonitor.start(queue: .main)
        // Refresh the per-phone smoothing readout while anyone is connected.
        smoothingTask = Task { [weak self] in
            while !Task.isCancelled {
                try? await Task.sleep(for: .seconds(1), tolerance: .milliseconds(200))
                guard !Task.isCancelled else { break }
                self?.refreshSmoothing()
            }
        }
    }

    deinit { smoothingTask?.cancel(); heartbeatTask?.cancel(); refusingTask?.cancel(); menuTimeout?.cancel(); pathMonitor.cancel() }

    private func refreshSmoothing() {
        guard !remotes.isEmpty else { return }
        engine.smoothing { values in
            Task { @MainActor in
                for i in self.remotes.indices {
                    self.remotes[i].smoothingMs = values[self.remotes[i].id]
                }
            }
        }
    }

    private func save(_ value: Any, _ key: String) { UserDefaults.standard.set(value, forKey: key) }

    private func pushSettings() {
        engine.configure(sensitivity: sensitivity, scrollSpeed: scrollSpeed,
                         naturalScrolling: naturalScrolling, smoothing: smoothing)
    }

    // MARK: - Launch at login

    func setLaunchAtLogin(_ enabled: Bool) {
        do {
            if enabled { try SMAppService.mainApp.register() }
            else { try SMAppService.mainApp.unregister() }
        } catch {
            NSLog("Glide: launch-at-login change failed: \(error)")
        }
        launchAtLogin = SMAppService.mainApp.status == .enabled
    }

    // MARK: - Lifecycle

    func start() {
        guard listener == nil, motionListener == nil else { return }
        do {
            // Motion first, so its port is bound before Bonjour advertises
            // and any phone can say hello.
            let motion = try NWListener(using: GlideSecurity.motionParameters(passcode: passcode))
            motion.stateUpdateHandler = { [weak self] state in
                Task { @MainActor in self?.handleMotionListenerState(state, motion: motion) }
            }
            motion.newConnectionHandler = { [weak self] connection in
                Task { @MainActor in self?.acceptMotion(connection) }
            }
            motion.start(queue: queue)
            motionListener = motion
        } catch {
            NSLog("Glide: motion listener failed, falling back to TCP only: \(error)")
            startControlListener()
        }
    }

    private func handleMotionListenerState(_ newState: NWListener.State, motion: NWListener) {
        guard motionListener === motion else { return }
        switch newState {
        case .ready:
            startControlListener()
        case let .failed(error):
            NSLog("Glide: motion listener failed: \(error)")
            motion.cancel()
            motionListener = nil
            // Keep working over TCP if UDP couldn't bind.
            startControlListener()
        default:
            break
        }
    }

    private func startControlListener() {
        guard listener == nil else { return }
        do {
            let listener = try NWListener(using: GlideSecurity.parameters(passcode: passcode))
            listener.service = NWListener.Service(name: hostName, type: GlideService.type)
            listener.stateUpdateHandler = { [weak self] state in
                Task { @MainActor in self?.handleListenerState(state) }
            }
            listener.newConnectionHandler = { [weak self] connection in
                Task { @MainActor in self?.accept(connection) }
            }
            listener.start(queue: queue)
            self.listener = listener
            updateNearby()
        } catch {
            state = .failed(error.localizedDescription)
        }
    }

    /// Peer-to-peer Wi-Fi goes to sleep about two seconds after the last
    /// packet, and an idle phone then stops answering altogether, so the
    /// keepalive would drop it 10 s after the last touch. Steady traffic while
    /// a phone is connected that way keeps the link up.
    private func updateHeartbeat() {
        guard sessions.values.contains(where: { $0.nearby && $0.greeted }) else {
            heartbeatTask?.cancel(); heartbeatTask = nil
            return
        }
        guard heartbeatTask == nil else { return }
        heartbeatTask = Task { [weak self] in
            while !Task.isCancelled {
                guard let self else { return }
                for session in self.sessions.values where session.nearby && session.greeted {
                    session.control.send(content: GlideMessage.heartbeat.wire, completion: .idempotent)
                }
                try? await Task.sleep(for: .milliseconds(200), tolerance: .milliseconds(50))
            }
        }
    }

    // MARK: - Nearby, without a shared network

    /// The menu is where people look when their phone can't find the Mac (and
    /// where the code is), so opening it also makes the Mac reachable directly.
    func menuOpened(_ open: Bool) {
        menuTimeout?.cancel()
        if open {
            menuInUse = true
            updateNearby()
        } else {
            menuTimeout = Task { [weak self] in
                try? await Task.sleep(for: .seconds(60))
                guard let self, !Task.isCancelled else { return }
                self.menuInUse = false
                self.updateNearby()
            }
        }
    }

    /// Peer-to-peer Wi-Fi makes everything else on the Mac's Wi-Fi stutter,
    /// even when no phone is using it, so it's on only when the Mac isn't on
    /// Wi-Fi anyway, when a phone is connected that way, or when the menu is
    /// in use and no phone is connected. A phone's hotspot is an ordinary
    /// network and doesn't need it.
    private func updateNearby() {
        let wanted = listener != nil && (!usesWiFi
            || sessions.values.contains(where: \.nearby)
            || (menuInUse && !sessions.values.contains(where: \.greeted)))
        if wanted { startNearby() } else { stopNearby() }
    }

    private func startNearby() {
        guard nearbyMotionListener == nil, nearbyListener == nil else { return }
        do {
            // Motion first here too: `welcome` needs its port.
            let motion = try NWListener(using: GlideSecurity.motionParameters(passcode: passcode, nearby: true))
            let control = try NWListener(using: GlideSecurity.parameters(passcode: passcode, nearby: true))
            motion.newConnectionHandler = { [weak self] connection in
                Task { @MainActor in self?.acceptMotion(connection) }
            }
            motion.stateUpdateHandler = { [weak self] state in
                Task { @MainActor in
                    guard let self, self.nearbyMotionListener === motion else { return }
                    if case .ready = state { control.start(queue: self.queue) }
                    if case let .failed(error) = state { self.nearbyFailed(error) }
                }
            }
            control.service = NWListener.Service(name: hostName, type: GlideService.nearbyType)
            control.newConnectionHandler = { [weak self] connection in
                Task { @MainActor in self?.accept(connection, nearby: true) }
            }
            control.stateUpdateHandler = { [weak self] state in
                Task { @MainActor in
                    guard let self, self.nearbyListener === control else { return }
                    if case let .failed(error) = state { self.nearbyFailed(error) }
                }
            }
            nearbyMotionListener = motion
            nearbyListener = control
            motion.start(queue: queue)
        } catch {
            nearbyFailed(error)
        }
    }

    /// The shared network still works, so this isn't worth an error in the
    /// menu. The next change of network or opening of the menu tries again.
    private func nearbyFailed(_ error: Error) {
        NSLog("Glide: nearby listener failed: \(error)")
        stopNearby()
    }

    private func stopNearby() {
        nearbyListener?.cancel(); nearbyListener = nil
        nearbyMotionListener?.cancel(); nearbyMotionListener = nil
    }

    func stop() {
        for session in sessions.values { close(session) }
        sessions.removeAll()
        publishRemotes()
        listener?.cancel(); listener = nil
        motionListener?.cancel(); motionListener = nil
        stopNearby()
        state = .idle
    }

    /// Issues a new pairing code and restarts advertising so it takes effect.
    /// Connected remotes are dropped; they'll need the new code.
    func regeneratePasscode() {
        let code = GlideSecurity.generatePasscode()
        UserDefaults.standard.set(code, forKey: passcodeKey)
        passcode = code
        // Guesses at the old code say nothing about the new one.
        wrongCodes = WrongCodeLimit()
        refusingTask?.cancel()
        refusing = false
        if listener != nil || motionListener != nil {
            stop()
            start()
        }
    }

    /// Disconnects one remote but keeps advertising for others.
    func disconnect(_ id: UInt8) {
        guard let session = sessions.removeValue(forKey: id) else { return }
        close(session)
        publishRemotes()
    }

    // MARK: - Listener

    private func handleListenerState(_ newState: NWListener.State) {
        switch newState {
        case .ready:
            state = .advertising
        case let .failed(error):
            state = .failed(error.localizedDescription)
            listener?.cancel(); listener = nil
            motionListener?.cancel(); motionListener = nil
            stopNearby()
        case .cancelled:
            if case .failed = state { return }
            state = .idle
        default:
            break
        }
    }

    // MARK: - Control sessions

    private func accept(_ connection: NWConnection, nearby: Bool = false) {
        guard let attempt = wrongCodes.begin(from: connection.endpoint.address,
                                             now: ProcessInfo.processInfo.systemUptime) else {
            connection.cancel()
            showRefusing()
            return
        }
        let id = allocateSessionID()
        let session = Session(id: id, control: connection, nearby: nearby, attempt: attempt)
        sessions[id] = session

        connection.stateUpdateHandler = { [weak self] state in
            switch state {
            case .ready:
                Task { @MainActor in self?.codeWasRight(id, connection) }
            case let .failed(error):
                Task { @MainActor in self?.drop(id, connection, error: error) }
            case .cancelled:
                Task { @MainActor in self?.drop(id, connection) }
            default: break
            }
        }
        connection.start(queue: queue)
        receiveControl(on: connection, id: id)

        // A connection that never finishes its handshake would hold its try
        // for good.
        queue.asyncAfter(deadline: .now() + 15) { [weak self] in
            Task { @MainActor in
                guard let self, let session = self.sessions[id], session.control === connection,
                      session.attempt != nil else { return }
                self.drop(id, connection)
            }
        }
    }

    private func codeWasRight(_ id: UInt8, _ connection: NWConnection) {
        guard let session = sessions[id], session.control === connection,
              let attempt = session.attempt else { return }
        wrongCodes.succeeded(attempt)
        session.attempt = nil
    }

    private func showRefusing() {
        if !refusing { NSLog("Glide: too many wrong codes, turning connections away") }
        refusing = true
        refusingTask?.cancel()
        refusingTask = Task { [weak self] in
            try? await Task.sleep(for: .seconds(60))
            guard !Task.isCancelled else { return }
            self?.refusing = false
        }
    }

    private func allocateSessionID() -> UInt8 {
        repeat {
            nextSessionID = nextSessionID == .max ? 1 : nextSessionID + 1
        } while sessions[nextSessionID] != nil
        return nextSessionID
    }

    private nonisolated func receiveControl(on connection: NWConnection, id: UInt8) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 16 * 1024) { [weak self] data, _, isComplete, error in
            guard let self else { return }
            // Already on the input queue: decode and inject without a hop.
            if let data, !data.isEmpty { self.engine.ingestControl(data, session: id) }
            if isComplete || error != nil {
                Task { @MainActor in self.drop(id, connection, error: error) }
                return
            }
            self.receiveControl(on: connection, id: id)
        }
    }

    private func greet(_ id: UInt8, name: String) {
        guard let session = sessions[id] else { return }
        session.name = name
        session.greeted = true
        let port = (session.nearby ? nearbyMotionListener : motionListener)?.port?.rawValue ?? 0
        session.control.send(content: GlideMessage.welcome(name: hostName, session: id,
                                                           motionPort: port).wire,
                             completion: .idempotent)
        publishRemotes()
    }

    private func watchMedia(_ id: UInt8, _ on: Bool) {
        guard let session = sessions[id], session.greeted else { return }
        session.watchesMedia = on
        if on, let current = nowPlaying.current { report(current, to: session) }
        updateNowPlaying()
    }

    private func report(_ state: GlideNowPlaying?, to session: Session) {
        session.control.send(content: GlideMessage.nowPlaying(state).wire, completion: .idempotent)
    }

    private func updateNowPlaying() {
        if sessions.values.contains(where: \.watchesMedia) { nowPlaying.start() } else { nowPlaying.stop() }
    }

    private func drop(_ id: UInt8, _ connection: NWConnection, error: NWError? = nil) {
        guard let session = sessions[id], session.control === connection else { return }
        if let attempt = session.attempt, !WrongCodeLimit.isWrongCode(error) { wrongCodes.giveBack(attempt) }
        session.attempt = nil
        sessions[id] = nil
        close(session)
        publishRemotes()
    }

    private func close(_ session: Session) {
        session.control.cancel()
        session.motion?.cancel()
        engine.endSession(session.id)
    }

    private func publishRemotes() {
        var list = sessions.values
            .filter(\.greeted)
            .map { session in
                ConnectedRemote(id: session.id, name: session.name, motionBound: session.motion != nil,
                                smoothingMs: remotes.first { $0.id == session.id }?.smoothingMs)
            }
            .sorted { $0.id < $1.id }
        // iOS reports every phone as just "iPhone" to apps, so number
        // duplicates to keep two phones apart.
        var seen: [String: Int] = [:]
        for i in list.indices {
            let n = (seen[list[i].name] ?? 0) + 1
            seen[list[i].name] = n
            if n > 1 { list[i].name += " \(n)" }
        }
        remotes = list
        updateNearby()
        updateHeartbeat()
        updateNowPlaying()
        if sessions.isEmpty, let held = activity {
            ProcessInfo.processInfo.endActivity(held)
            activity = nil
        } else if !sessions.isEmpty, activity == nil {
            activity = ProcessInfo.processInfo.beginActivity(
                options: [.latencyCritical, .userInitiatedAllowingIdleSystemSleep],
                reason: "A phone is connected to Glide")
        }
    }

    // MARK: - Motion channel

    private func acceptMotion(_ connection: NWConnection) {
        // DTLS ignores a wrong code without failing, so guesses here couldn't
        // be counted. Only a phone that already got in with the code may open
        // this channel.
        let address = connection.endpoint.address
        guard sessions.values.contains(where: { $0.greeted && $0.control.endpoint.address == address }) else {
            connection.cancel()
            return
        }
        // Unbound until its first datagram names a live session.
        connection.stateUpdateHandler = { state in
            if case .failed = state { connection.cancel() }
        }
        connection.start(queue: queue)
        receiveMotion(on: connection, session: nil)

        // A motion flow that never binds (wrong code, stray peer) is reaped.
        queue.asyncAfter(deadline: .now() + 10) { [weak self] in
            Task { @MainActor in
                guard let self else { return }
                if !self.sessions.values.contains(where: { $0.motion === connection }) {
                    connection.cancel()
                }
            }
        }
    }

    private nonisolated func receiveMotion(on connection: NWConnection, session: UInt8?) {
        connection.receiveMessage { [weak self] data, _, _, error in
            guard let self else { return }
            if error != nil { connection.cancel(); return }
            var bound = session
            if let data, !data.isEmpty {
                if bound == nil {
                    // The first datagram (or an early motion datagram if the
                    // standalone bind was lost) starts with `.bind(session)`.
                    var decoder = GlideFrameDecoder()
                    decoder.append(data)
                    if case let .bind(id)? = decoder.next() {
                        bound = id
                        Task { @MainActor in self.bind(connection, to: id) }
                        self.engine.ingestMotion(data, session: id)
                    }
                } else if let id = bound {
                    self.engine.ingestMotion(data, session: id)
                }
            }
            self.receiveMotion(on: connection, session: bound)
        }
    }

    private func bind(_ connection: NWConnection, to id: UInt8) {
        guard let session = sessions[id] else { connection.cancel(); return }
        if session.motion !== connection {
            session.motion?.cancel()
            session.motion = connection
            publishRemotes()
        }
    }
}
