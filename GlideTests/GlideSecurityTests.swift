import XCTest
import Network
import Security

final class GlideSecurityTests: XCTestCase {

    func testControlChannelNegotiatesForwardSecretChaCha20PSK() throws {
        try assertHandshake(dtls: false)
    }

    func testMotionChannelNegotiatesForwardSecretChaCha20PSK() throws {
        try assertHandshake(dtls: true)
    }

    func testNearbyChannelsUseTheSameSecurity() throws {
        try assertHandshake(dtls: false, nearby: true)
        try assertHandshake(dtls: true, nearby: true)
    }

    func testOnlyNearbyTurnsOnPeerToPeer() {
        XCTAssertFalse(GlideSecurity.parameters(passcode: "482910").includePeerToPeer)
        XCTAssertFalse(GlideSecurity.motionParameters(passcode: "482910").includePeerToPeer)
        XCTAssertTrue(GlideSecurity.parameters(passcode: "482910", nearby: true).includePeerToPeer)
        XCTAssertTrue(GlideSecurity.motionParameters(passcode: "482910", nearby: true).includePeerToPeer)
    }

    private func assertHandshake(dtls: Bool, nearby: Bool = false) throws {
        let queue = DispatchQueue(label: "glide.security.test")
        let passcode = "482910"
        let params = dtls
            ? GlideSecurity.motionParameters(passcode: passcode, nearby: nearby)
            : GlideSecurity.parameters(passcode: passcode, nearby: nearby)

        let ready = expectation(description: "handshake")
        let received = expectation(description: "message")
        let expected = GlideMessage.move(dx: 4.5, dy: -2.25, t: 1234)

        let listener = try NWListener(using: params)
        final class Box: @unchecked Sendable {
            var server: NWConnection?
            var client: NWConnection?
            var negotiated: UInt16 = 0
            var decoded: GlideMessage?
        }
        let box = Box()

        listener.newConnectionHandler = { conn in
            box.server = conn
            conn.start(queue: queue)
            if dtls {
                conn.receiveMessage { data, _, _, _ in
                    if let data {
                        var decoder = GlideFrameDecoder()
                        decoder.append(data)
                        box.decoded = decoder.next()
                    }
                    received.fulfill()
                }
            } else {
                conn.receive(minimumIncompleteLength: 1, maximumLength: 256) { data, _, _, _ in
                    if let data {
                        var decoder = GlideFrameDecoder()
                        decoder.append(data)
                        box.decoded = decoder.next()
                    }
                    received.fulfill()
                }
            }
        }

        listener.stateUpdateHandler = { state in
            guard case .ready = state, let port = listener.port else { return }
            let client = NWConnection(host: .ipv4(.loopback), port: port, using: params)
            box.client = client
            client.stateUpdateHandler = { clientState in
                guard case .ready = clientState else { return }
                if let meta = client.metadata(definition: NWProtocolTLS.definition) as? NWProtocolTLS.Metadata {
                    box.negotiated = sec_protocol_metadata_get_negotiated_tls_ciphersuite(
                        meta.securityProtocolMetadata
                    ).rawValue
                }
                client.send(content: expected.wire, completion: .idempotent)
                ready.fulfill()
            }
            client.start(queue: queue)
        }

        listener.start(queue: queue)
        defer {
            box.client?.cancel()
            box.server?.cancel()
            listener.cancel()
        }

        wait(for: [ready, received], timeout: 5)
        XCTAssertEqual(box.negotiated, GlideSecurity.pskCipherSuite)
        XCTAssertEqual(box.decoded, expected)
    }
}
