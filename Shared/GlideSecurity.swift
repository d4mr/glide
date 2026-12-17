//
//  GlideSecurity.swift
//  Glide — shared TLS pairing used by both the host and the remote.
//
//  Both channels (TLS/TCP control, DTLS/UDP motion) use the same key.
//
//  Security model: a short numeric pairing code shown on the Mac is hashed
//  into a 256-bit pre-shared key. Both ends start TLS with that PSK, so the
//  session is encrypted end-to-end AND mutually authenticated — a device that
//  doesn't know the code simply fails the handshake and can't connect. No
//  certificates, no accounts, no server.
//

import Foundation
import Network
import CryptoKit
import Security

enum GlideSecurity {
    /// PSK identity hint (not secret) exchanged during the TLS handshake.
    private static let identity = "glide"

    /// TLS_PSK_WITH_AES_128_GCM_SHA256 — the PSK cipher suite both ends use.
    private static let pskCipherSuite: UInt16 = 0x00A8

    /// Control channel: TLS over TCP, PSK-authenticated with `passcode`.
    /// Used identically by the listener (host) and the connection (remote).
    static func parameters(passcode: String) -> NWParameters {
        let tcp = NWProtocolTCP.Options()
        tcp.noDelay = true            // never batch small writes (Nagle)
        tcp.enableKeepalive = true    // notice a phone that vanished
        tcp.keepaliveIdle = 4
        tcp.keepaliveInterval = 2
        tcp.keepaliveCount = 3
        let params = NWParameters(tls: tlsOptions(passcode: passcode, version: .TLSv12), tcp: tcp)
        return tuned(params)
    }

    /// Motion channel: DTLS over UDP with the same key. Datagrams are never
    /// retransmitted, so a lost packet can't hold up the ones behind it.
    static func motionParameters(passcode: String) -> NWParameters {
        tuned(NWParameters(dtls: tlsOptions(passcode: passcode, version: .DTLSv12),
                           udp: NWProtocolUDP.Options()))
    }

    /// Peer-to-peer (AWDL) lets Glide work with no shared router, but while
    /// it's in use the Wi-Fi radio keeps hopping to the AWDL channel, and
    /// packets on the normal network stall for up to ~100 ms. Measured on
    /// 2026-12-17: p95 lateness 70–100 ms with it on. Off by default.
    static let peerToPeer = false

    private static func tuned(_ params: NWParameters) -> NWParameters {
        params.includePeerToPeer = peerToPeer
        // Marks packets for the Wi-Fi voice queue (WMM AC_VO), the lowest
        // latency class the radio has.
        params.serviceClass = .interactiveVoice
        return params
    }

    private static func tlsOptions(passcode: String, version: tls_protocol_version_t) -> NWProtocolTLS.Options {
        let tlsOptions = NWProtocolTLS.Options()
        let sec = tlsOptions.securityProtocolOptions

        // Derive a stable 256-bit key from the pairing code.
        let keyData = Data(SHA256.hash(data: Data(passcode.utf8)))
        let idData = Data(identity.utf8)

        sec_protocol_options_add_pre_shared_key(sec,
            dispatchData(keyData) as __DispatchData,
            dispatchData(idData) as __DispatchData)

        if let suite = tls_ciphersuite_t(rawValue: pskCipherSuite) {
            sec_protocol_options_append_tls_ciphersuite(sec, suite)
        }
        sec_protocol_options_set_min_tls_protocol_version(sec, version)
        return tlsOptions
    }

    /// A fresh six-digit pairing code.
    static func generatePasscode() -> String {
        String(format: "%06u", UInt32.random(in: 0...999_999))
    }

    private static func dispatchData(_ data: Data) -> DispatchData {
        data.withUnsafeBytes { DispatchData(bytes: $0) }
    }
}
