//
//  WrongCodeLimit.swift
//  Glide (macOS host)
//
//  Slows down anyone guessing the pairing code. Six digits only hold up if
//  they can't be tried quickly.
//

import Foundation
import Network

/// Each address gets a few wrong codes, then one more every 30 seconds. All
/// addresses together share a larger allowance, because one computer can use
/// many. A phone that has paired from its address before skips the shared one,
/// so somebody else's guessing doesn't keep it out.
///
/// A try is taken when a connection arrives and given back unless the code
/// turns out to be wrong. Opening many connections at once gains nothing, and
/// a phone with a poor signal isn't punished for it.
struct WrongCodeLimit {
    static let perAddress = 5
    static let perAddressRefill: TimeInterval = 30
    static let shared = 20
    static let sharedRefill: TimeInterval = 10

    /// One connection's try, to hand back with `giveBack` or `succeeded`.
    struct Try: Equatable {
        fileprivate let address: String
        fileprivate let usesShared: Bool
    }

    private struct Allowance {
        var used = 0.0
        var updated: TimeInterval

        mutating func refill(every interval: TimeInterval, now: TimeInterval) {
            used = max(0, used - max(0, now - updated) / interval)
            updated = now
        }
    }

    private var addresses: [String: Allowance] = [:]
    private var everyone = Allowance(updated: 0)
    private var paired: Set<String> = []

    /// Nil when this address, or everyone together, has to wait.
    /// `now` is any clock that only moves forward, in seconds.
    mutating func begin(from address: String, now: TimeInterval) -> Try? {
        everyone.refill(every: Self.sharedRefill, now: now)
        for key in addresses.keys { addresses[key]?.refill(every: Self.perAddressRefill, now: now) }
        addresses = addresses.filter { $0.value.used > 0 }

        let usesShared = !paired.contains(address)
        let used = addresses[address]?.used ?? 0
        guard used <= Double(Self.perAddress - 1),
              !usesShared || everyone.used <= Double(Self.shared - 1) else { return nil }
        addresses[address, default: Allowance(updated: now)].used += 1
        if usesShared { everyone.used += 1 }
        return Try(address: address, usesShared: usesShared)
    }

    /// The connection ended without saying anything about the code.
    mutating func giveBack(_ attempt: Try) {
        if let used = addresses[attempt.address]?.used {
            addresses[attempt.address]?.used = max(0, used - 1)
        }
        if attempt.usesShared { everyone.used = max(0, everyone.used - 1) }
    }

    /// The code was right.
    mutating func succeeded(_ attempt: Try) {
        giveBack(attempt)
        paired.insert(attempt.address)
    }

    /// Whether a connection that never got through failed because of its code.
    /// Hanging up halfway is reported as a TLS error as well, but says nothing
    /// about the code.
    static func isWrongCode(_ error: NWError?) -> Bool {
        guard case let .tls(status)? = error else { return false }
        return ![errSSLClosedGraceful, errSSLClosedAbort, errSSLClosedNoNotify].contains(status)
    }
}

extension NWEndpoint {
    /// The other side's address without its port or interface.
    var address: String {
        guard case let .hostPort(host, _) = self else { return "\(self)" }
        switch host {
        case let .ipv4(ip): return ip.rawValue.map(String.init).joined(separator: ".")
        case let .ipv6(ip):
            if let v4 = ip.asIPv4 { return v4.rawValue.map(String.init).joined(separator: ".") }
            return ip.rawValue.map { String(format: "%02x", $0) }.joined()
        case let .name(name, _): return name
        @unknown default: return "\(host)"
        }
    }
}
