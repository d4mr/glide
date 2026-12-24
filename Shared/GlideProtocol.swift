//
//  GlideProtocol.swift
//  Glide — shared wire protocol between the iOS remote and the macOS host.
//
//  Platform-agnostic on purpose: no UIKit / AppKit imports so the exact same
//  file compiles into both app targets.
//
//  Wire format
//  ───────────
//  Built for the lowest possible latency, so there is no per-frame length
//  prefix and nothing is wider than it has to be. Every message starts with a
//  one-byte tag that alone decides its size:
//
//    • tags below 0x80 are fixed-size; the hot path lives here.
//      A pointer move is 7 bytes, a click is 1.
//    • tags 0x80 and up are followed by a one-byte payload length, so a peer
//      can skip a variable message it doesn't understand.
//
//  Pointer and scroll deltas are signed 16-bit fixed point in 1/16 pt. The
//  sender carries the rounding remainder forward (see `MotionQuantizer`), so
//  nothing drifts. Each carries the moment the finger was sampled, a 16-bit
//  clock in 1/4 ms that wraps every 16 s (see `GlideClock`). Wi-Fi delivers
//  packets in clumps; with the sample times the host can replay motion at
//  the pace the finger actually moved instead of the pace packets arrived.
//
//  Transport
//  ─────────
//  Two encrypted channels, both keyed by the pairing code:
//    • control: TLS over TCP. Hello and welcome, clicks, keys, text, media.
//      Reliable and ordered.
//    • motion: DTLS over UDP. Moves and scrolls. One lost datagram costs one
//      frame of movement instead of stalling everything behind it the way
//      TCP retransmission would. Button down/up are mirrored onto it too
//      (deduplicated by the host) so a drag starts in step with the motion.
//  Several messages may share one datagram or TCP segment; the decoder
//  doesn't care.
//

import Foundation

/// Bonjour service type both apps agree on. The host advertises it; the
/// remote browses for it.
public enum GlideService {
    public static let type = "_glide._tcp"
    /// Advertised only while the Mac is reachable without a shared network.
    public static let nearbyType = "_glide-nearby._tcp"
    public static let domain = "local."
    public static let protocolVersion: UInt8 = 2
    /// Fixed-point scale for move / scroll deltas (1/16 pt).
    public static let motionScale: Float = 16
}

/// Which mouse button an event refers to.
public enum GlideButton: UInt8, Sendable {
    case left = 0
    case right = 1
}

/// Modifier keys carried alongside a keystroke.
public struct GlideModifiers: OptionSet, Sendable, Hashable {
    public let rawValue: UInt8
    public init(rawValue: UInt8) { self.rawValue = rawValue }

    public static let command = GlideModifiers(rawValue: 1 << 0)
    public static let shift   = GlideModifiers(rawValue: 1 << 1)
    public static let option  = GlideModifiers(rawValue: 1 << 2)
    public static let control = GlideModifiers(rawValue: 1 << 3)
}

/// Non-text keys that can't be expressed as a Unicode string and instead map
/// to a virtual keycode on the host.
public enum GlideSpecialKey: UInt8, Sendable {
    case `return`     = 0
    case delete       = 1   // backspace
    case tab          = 2
    case escape       = 3
    case left         = 4
    case right        = 5
    case up           = 6
    case down         = 7
    case space        = 8
    case forwardDelete = 9
}

/// Media / system keys that map to the Mac's special function keys.
public enum GlideMediaKey: UInt8, Sendable {
    case playPause     = 0
    case nextTrack     = 1
    case previousTrack = 2
    case fastForward   = 3
    case rewind        = 4
    case volumeUp      = 5
    case volumeDown    = 6
    case mute          = 7
}

/// What the Mac is playing, as its own Now Playing control shows it.
public struct GlideNowPlaying: Sendable, Equatable {
    public var playing: Bool
    public var title: String
    public var artist: String
    public var app: String

    public init(playing: Bool, title: String = "", artist: String = "", app: String = "") {
        self.playing = playing; self.title = title; self.artist = artist; self.app = app
    }
}

/// Every event that can travel over the wire, in either direction.
public enum GlideMessage: Sendable, Equatable {
    /// Relative pointer movement in points (1/16 pt precision on the wire),
    /// sampled at `t` on the sender's `GlideClock`.
    case move(dx: Float, dy: Float, t: UInt16)
    /// Two-axis scroll in points (1/16 pt precision on the wire), sampled at `t`.
    case scroll(dx: Float, dy: Float, t: UInt16)
    /// Fingers landed on the glass: stops any coasting scroll immediately.
    case touchDown
    /// Scroll fingers left the glass at `t`: ends the scroll gesture and
    /// coasts if it was a fling.
    case scrollEnd(t: UInt16)
    case mouseDown(GlideButton)
    case mouseUp(GlideButton)
    case click(GlideButton)
    /// A special key plus active modifiers.
    case key(GlideSpecialKey, GlideModifiers)
    /// A media / system key (play-pause, volume, …).
    case media(GlideMediaKey)
    /// Remote → host, first datagram on the motion channel: ties it to the
    /// control session the host assigned in `welcome`.
    case bind(session: UInt8)

    /// Unicode text to type verbatim (≤ 255 UTF-8 bytes per message).
    case text(String)
    /// One character pressed with modifiers held: ⌘C, ⌘Space, ⌃⌥⌘T…
    case shortcut(String, GlideModifiers)
    /// Remote → host, first message on the control channel.
    case hello(name: String, version: UInt8)
    /// Host → remote reply: the motion channel's UDP port and the session id
    /// to bind it to.
    case welcome(name: String, session: UInt8, motionPort: UInt16)
    /// Remote → host: start or stop reporting what's playing.
    case watchMedia(Bool)
    /// Host → remote: what's playing, or nil if the Mac can't tell.
    case nowPlaying(GlideNowPlaying?)
    /// Host → remote, on a direct link only: keeps the radios awake. Remotes
    /// from before it existed skip it.
    case heartbeat

    // MARK: Tags

    fileprivate enum Tag: UInt8 {
        // Fixed size (< 0x80).
        case move = 0x01, scroll = 0x02, touchDown = 0x03, scrollEnd = 0x04
        case downLeft = 0x10, downRight = 0x11, upLeft = 0x12, upRight = 0x13
        case clickLeft = 0x14, clickRight = 0x15
        case key = 0x20, media = 0x21
        case bind = 0x31
        // Variable size (≥ 0x80): tag, u8 payload length, payload.
        case text = 0x80, shortcut = 0x81, hello = 0x82, welcome = 0x83
        case watchMedia = 0x84, nowPlaying = 0x85, heartbeat = 0x86

        /// Total size including the tag, for fixed-size messages.
        var fixedSize: Int? {
            switch self {
            case .move, .scroll: return 7
            case .touchDown, .downLeft, .downRight, .upLeft, .upRight,
                 .clickLeft, .clickRight: return 1
            case .media, .bind: return 2
            case .scrollEnd, .key: return 3
            case .text, .shortcut, .hello, .welcome, .watchMedia, .nowPlaying, .heartbeat: return nil
            }
        }
    }

    /// Size of a fixed message whose tag this build doesn't know. Unknown
    /// fixed tags can't be skipped, so the stream is resynced instead.
    fileprivate static func isVariable(_ rawTag: UInt8) -> Bool { rawTag >= 0x80 }
}

// MARK: - Encoding

public extension GlideMessage {
    /// Appends this message's wire bytes to `data`.
    func encode(into data: inout Data) {
        switch self {
        case let .move(dx, dy, t):
            data.append(Tag.move.rawValue); data.appendFixed(dx); data.appendFixed(dy); data.appendU16(t)
        case let .scroll(dx, dy, t):
            data.append(Tag.scroll.rawValue); data.appendFixed(dx); data.appendFixed(dy); data.appendU16(t)
        case .touchDown:
            data.append(Tag.touchDown.rawValue)
        case let .scrollEnd(t):
            data.append(Tag.scrollEnd.rawValue); data.appendU16(t)
        case let .mouseDown(b):
            data.append((b == .left ? Tag.downLeft : Tag.downRight).rawValue)
        case let .mouseUp(b):
            data.append((b == .left ? Tag.upLeft : Tag.upRight).rawValue)
        case let .click(b):
            data.append((b == .left ? Tag.clickLeft : Tag.clickRight).rawValue)
        case let .key(key, mods):
            data.append(Tag.key.rawValue); data.append(key.rawValue); data.append(mods.rawValue)
        case let .media(key):
            data.append(Tag.media.rawValue); data.append(key.rawValue)
        case let .bind(session):
            data.append(Tag.bind.rawValue); data.append(session)
        case let .text(string):
            data.appendVariable(.text, Data(string.utf8.prefix(255)))
        case let .shortcut(character, mods):
            data.appendVariable(.shortcut, [mods.rawValue] + Data(character.utf8.prefix(254)))
        case let .hello(name, version):
            data.appendVariable(.hello, [version] + Data(name.utf8.prefix(254)))
        case let .welcome(name, session, port):
            data.appendVariable(.welcome,
                                [session, UInt8(port >> 8), UInt8(port & 0xFF)] + Data(name.utf8.prefix(252)))
        case let .watchMedia(on):
            data.appendVariable(.watchMedia, [on ? 1 : 0])
        case let .nowPlaying(state):
            // State byte (0 unknown, 1 paused, 2 playing), then each string
            // after its length.
            var payload = Data([state.map { $0.playing ? 2 : 1 } ?? 0])
            if let state {
                for (string, limit) in [(state.title, 120), (state.artist, 80), (state.app, 48)] {
                    let bytes = string.utf8Prefix(limit)
                    payload.append(UInt8(bytes.count)); payload.append(bytes)
                }
            }
            data.appendVariable(.nowPlaying, payload)
        case .heartbeat:
            data.appendVariable(.heartbeat, [])
        }
    }

    /// The message's wire bytes.
    var wire: Data {
        var data = Data(capacity: 7)
        encode(into: &data)
        return data
    }

    /// Splits text into messages that each fit the one-byte length, without
    /// breaking a grapheme cluster.
    static func textMessages(_ string: String) -> [GlideMessage] {
        var out: [GlideMessage] = []
        var chunk = ""
        for character in string {
            if chunk.utf8.count + String(character).utf8.count > 255 {
                out.append(.text(chunk)); chunk = ""
            }
            chunk.append(character)
        }
        if !chunk.isEmpty { out.append(.text(chunk)) }
        return out
    }
}

// MARK: - Decoding

/// Decodes a byte stream (TCP) or a datagram (UDP) into messages. Feed it
/// bytes as they arrive and drain with `next()`. Not thread-safe; drive it
/// from one queue.
public struct GlideFrameDecoder {
    private var buffer = Data()
    private var offset = 0

    public init() {}

    public mutating func append(_ chunk: Data) {
        if offset == buffer.count {
            buffer.removeAll(keepingCapacity: true)
            offset = 0
        }
        buffer.append(chunk)
    }

    /// Pops the next complete message, or nil if more bytes are needed.
    /// Unknown variable-size messages are skipped; an unknown fixed-size tag
    /// can't be measured, so the buffer is dropped to resync.
    public mutating func next() -> GlideMessage? {
        defer {
            if offset == buffer.count {
                buffer.removeAll(keepingCapacity: true)
                offset = 0
            } else if offset >= 4096 {
                buffer = Data(buffer.dropFirst(offset))
                offset = 0
            }
        }
        while offset < buffer.count {
            let step: (message: GlideMessage?, consumed: Int, resync: Bool) = buffer.withUnsafeBytes { raw in
                let available = raw.count - offset
                let first = raw[offset]
                guard let tag = GlideMessage.Tag(rawValue: first) else {
                    if GlideMessage.isVariable(first) {
                        guard available >= 2 else { return (nil, 0, false) }
                        let total = 2 + Int(raw[offset + 1])
                        guard available >= total else { return (nil, 0, false) }
                        return (nil, total, false)
                    }
                    return (nil, 0, true)
                }

                let total: Int
                let payloadStart: Int
                if let fixed = tag.fixedSize {
                    total = fixed
                    payloadStart = offset + 1
                } else {
                    guard available >= 2 else { return (nil, 0, false) }
                    total = 2 + Int(raw[offset + 1])
                    payloadStart = offset + 2
                }
                guard available >= total else { return (nil, 0, false) }

                let payload = UnsafeRawBufferPointer(rebasing: raw[payloadStart..<(offset + total)])
                return (GlideMessage.decode(tag, payload), total, false)
            }

            if step.resync {
                buffer.removeAll(keepingCapacity: true)
                offset = 0
                return nil
            }
            guard step.consumed > 0 else { return nil }
            offset += step.consumed
            if let message = step.message { return message }
        }
        return nil
    }
}

private extension GlideMessage {
    static func decode(_ tag: Tag, _ b: UnsafeRawBufferPointer) -> GlideMessage? {
        switch tag {
        case .move:       return .move(dx: fixed(b[0], b[1]), dy: fixed(b[2], b[3]), t: UInt16(b[4]) << 8 | UInt16(b[5]))
        case .scroll:     return .scroll(dx: fixed(b[0], b[1]), dy: fixed(b[2], b[3]), t: UInt16(b[4]) << 8 | UInt16(b[5]))
        case .touchDown:  return .touchDown
        case .scrollEnd:  return .scrollEnd(t: UInt16(b[0]) << 8 | UInt16(b[1]))
        case .downLeft:   return .mouseDown(.left)
        case .downRight:  return .mouseDown(.right)
        case .upLeft:     return .mouseUp(.left)
        case .upRight:    return .mouseUp(.right)
        case .clickLeft:  return .click(.left)
        case .clickRight: return .click(.right)
        case .bind:       return .bind(session: b[0])
        case .heartbeat:  return .heartbeat
        case .media:
            return GlideMediaKey(rawValue: b[0]).map { .media($0) }
        case .key:
            return GlideSpecialKey(rawValue: b[0]).map { .key($0, GlideModifiers(rawValue: b[1])) }
        case .text:
            return .text(String(decoding: b, as: UTF8.self))
        case .shortcut:
            guard b.count >= 1 else { return nil }
            return .shortcut(String(decoding: b[1...], as: UTF8.self), GlideModifiers(rawValue: b[0]))
        case .hello:
            guard b.count >= 1 else { return nil }
            return .hello(name: String(decoding: b[1...], as: UTF8.self), version: b[0])
        case .welcome:
            guard b.count >= 3 else { return nil }
            return .welcome(name: String(decoding: b[3...], as: UTF8.self),
                            session: b[0], motionPort: UInt16(b[1]) << 8 | UInt16(b[2]))
        case .watchMedia:
            guard b.count >= 1 else { return nil }
            return .watchMedia(b[0] != 0)
        case .nowPlaying:
            guard b.count >= 1 else { return nil }
            guard b[0] != 0 else { return .nowPlaying(nil) }
            var strings: [String] = [], at = 1
            while strings.count < 3, at < b.count, at + 1 + Int(b[at]) <= b.count {
                strings.append(String(decoding: b[(at + 1)..<(at + 1 + Int(b[at]))], as: UTF8.self))
                at += 1 + Int(b[at])
            }
            guard strings.count == 3 else { return nil }
            return .nowPlaying(GlideNowPlaying(playing: b[0] == 2, title: strings[0],
                                               artist: strings[1], app: strings[2]))
        }
    }

    static func fixed(_ hi: UInt8, _ lo: UInt8) -> Float {
        Float(Int16(bitPattern: UInt16(hi) << 8 | UInt16(lo))) / GlideService.motionScale
    }
}

// MARK: - Clock

/// The sender's sample clock on the wire: 1/4 ms ticks, 16 bits, wrapping
/// every 16.4 s. Only differences matter; the host unwraps them.
public enum GlideClock {
    public static let tick: Double = 0.00025

    /// Stamp for a monotonic time in seconds (e.g. `UITouch.timestamp`).
    public static func stamp(_ seconds: Double) -> UInt16 {
        UInt16(truncatingIfNeeded: Int64((seconds / tick).rounded()))
    }

    /// Signed distance from `a` to `b` in seconds, assuming they are less
    /// than 8 s apart.
    public static func delta(from a: UInt16, to b: UInt16) -> Double {
        Double(Int16(bitPattern: b &- a)) * tick
    }
}

// MARK: - Motion quantizer

/// Turns float deltas into the 1/16-pt grid the wire carries, carrying the
/// remainder into the next event so slow, sub-pixel movement isn't lost.
public struct MotionQuantizer {
    private var rx: Float = 0
    private var ry: Float = 0

    public init() {}

    /// Returns the quantized delta to send, or nil if it rounds to zero.
    public mutating func quantize(dx: Float, dy: Float) -> (Float, Float)? {
        let s = GlideService.motionScale
        let limit = Float(Int16.max) / s
        let x = rx + dx, y = ry + dy
        let qx = max(-limit, min(limit, (x * s).rounded(.towardZero) / s))
        let qy = max(-limit, min(limit, (y * s).rounded(.towardZero) / s))
        rx = x - qx; ry = y - qy
        if qx == 0 && qy == 0 { return nil }
        return (qx, qy)
    }

    public mutating func reset() { rx = 0; ry = 0 }
}

// MARK: - Binary helpers

private extension String {
    /// As many whole characters as fit in `limit` UTF-8 bytes.
    func utf8Prefix(_ limit: Int) -> Data {
        var out = Data()
        for character in self {
            let bytes = String(character).utf8
            guard out.count + bytes.count <= limit else { break }
            out.append(contentsOf: bytes)
        }
        return out
    }
}

private extension Data {
    mutating func appendFixed(_ value: Float) {
        let scaled = (value * GlideService.motionScale).rounded()
        let clamped = Int16(Swift.max(Float(Int16.min), Swift.min(Float(Int16.max), scaled)))
        let bits = UInt16(bitPattern: clamped)
        append(UInt8(bits >> 8)); append(UInt8(bits & 0xFF))
    }

    mutating func appendU16(_ value: UInt16) {
        append(UInt8(value >> 8)); append(UInt8(value & 0xFF))
    }

    mutating func appendVariable(_ tag: GlideMessage.Tag, _ payload: some Collection<UInt8>) {
        append(tag.rawValue)
        append(UInt8(Swift.min(payload.count, 255)))
        append(contentsOf: payload.prefix(255))
    }
}
