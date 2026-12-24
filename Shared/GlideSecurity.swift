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

    /// TLS_ECDHE_PSK_WITH_CHACHA20_POLY1305_SHA256 — forward-secret AEAD PSK
    /// cipher suite supported on both TLS 1.2 and DTLS 1.2.
    static let pskCipherSuite: UInt16 = 0xCCAC

    /// Control channel: TLS over TCP, PSK-authenticated with `passcode`.
    /// Used identically by the listener (host) and the connection (remote).
    static func parameters(passcode: String, nearby: Bool = false) -> NWParameters {
        let tcp = NWProtocolTCP.Options()
        tcp.noDelay = true            // never batch small writes (Nagle)
        tcp.enableKeepalive = true    // notice a phone that vanished
        tcp.keepaliveIdle = 4
        tcp.keepaliveInterval = 2
        tcp.keepaliveCount = 3
        if nearby {
            // A direct link can go quiet for a few seconds while the radios
            // find each other again. Wait longer before giving up on it.
            tcp.keepaliveCount = 8
            tcp.connectionDropTime = 20
        }
        let params = NWParameters(tls: tlsOptions(passcode: passcode, version: .TLSv12), tcp: tcp)
        return tuned(params, nearby: nearby)
    }

    /// Motion channel: DTLS over UDP with the same key. Datagrams are never
    /// retransmitted, so a lost packet can't hold up the ones behind it.
    static func motionParameters(passcode: String, nearby: Bool = false) -> NWParameters {
        tuned(NWParameters(dtls: tlsOptions(passcode: passcode, version: .DTLSv12),
                           udp: NWProtocolUDP.Options()), nearby: nearby)
    }

    /// `nearby` turns on peer-to-peer Wi-Fi (AWDL), so the two devices can
    /// talk with no network in common. While it's on, the radio keeps hopping
    /// to the AWDL channel and packets on the normal network stall: measured
    /// p95 is 50–100 ms instead of 3, even for a listener nobody is using.
    /// So the shared network always comes first, and AWDL runs only when it's
    /// needed (`TouchpadServer.updateNearby`, `TouchpadClient.startBrowsing`).
    private static func tuned(_ params: NWParameters, nearby: Bool) -> NWParameters {
        params.includePeerToPeer = nearby
        // Marks packets for the Wi-Fi voice queue (WMM AC_VO), the lowest
        // latency class the radio has.
        params.serviceClass = .interactiveVoice
        return params
    }

    private static func tlsOptions(passcode: String, version: tls_protocol_version_t) -> NWProtocolTLS.Options {
        let tlsOptions = NWProtocolTLS.Options()
        let sec = tlsOptions.securityProtocolOptions

        // Derive a domain-separated 256-bit key from the pairing code.
        let key = HKDF<SHA256>.deriveKey(
            inputKeyMaterial: SymmetricKey(data: Data(passcode.utf8)),
            salt: Data("com.d4mr.glide.psk.v2".utf8),
            info: Data(identity.utf8),
            outputByteCount: 32
        )
        let keyData = key.withUnsafeBytes { Data($0) }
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
