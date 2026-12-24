import XCTest

final class GlideProtocolTests: XCTestCase {

    func testRoundTripAllMessageTypes() {
        let messages: [GlideMessage] = [
            .move(dx: 12.25, dy: -7.5, t: 0x1234),
            .scroll(dx: -0.0625, dy: 42.75, t: 0xABCD),
            .touchDown,
            .scrollEnd(t: 0xFFFF),
            .mouseDown(.left),
            .mouseDown(.right),
            .mouseUp(.left),
            .mouseUp(.right),
            .click(.left),
            .click(.right),
            .key(.left, [.control, .shift]),
            .key(.forwardDelete, [.command, .option]),
            .media(.playPause),
            .media(.volumeUp),
            .bind(session: 42),
            .text("hello 🌍 café"),
            .shortcut("c", [.command]),
            .hello(name: "iPhone", version: GlideService.protocolVersion),
            .welcome(name: "MacBook Pro", session: 7, motionPort: 54321),
            .watchMedia(true),
            .watchMedia(false),
            .heartbeat,
            .nowPlaying(nil),
            .nowPlaying(GlideNowPlaying(playing: false)),
            .nowPlaying(GlideNowPlaying(playing: true, title: "Café \"Live\"", artist: "Björk", app: "Music")),
        ]

        var stream = Data()
        for message in messages {
            message.encode(into: &stream)
        }

        // Feed one byte at a time to exercise partial-frame handling.
        var decoder = GlideFrameDecoder()
        var decoded: [GlideMessage] = []
        for byte in stream {
            decoder.append(Data([byte]))
            while let message = decoder.next() {
                decoded.append(message)
            }
        }
        XCTAssertEqual(decoded, messages)
    }

    func testLongNowPlayingIsCutAtWholeCharacters() {
        let long = GlideNowPlaying(playing: true, title: String(repeating: "🎧", count: 90),
                                   artist: String(repeating: "é", count: 90), app: String(repeating: "a", count: 90))
        var decoder = GlideFrameDecoder()
        decoder.append(GlideMessage.nowPlaying(long).wire + GlideMessage.click(.left).wire)
        XCTAssertEqual(decoder.next(), .nowPlaying(GlideNowPlaying(
            playing: true, title: String(repeating: "🎧", count: 30),
            artist: String(repeating: "é", count: 40), app: String(repeating: "a", count: 48))))
        XCTAssertEqual(decoder.next(), .click(.left))
    }

    func testBindPrefixedMotionDatagram() {
        var datagram = Data()
        GlideMessage.bind(session: 9).encode(into: &datagram)
        GlideMessage.move(dx: 3.5, dy: -1.25, t: 100).encode(into: &datagram)
        GlideMessage.move(dx: 2.0, dy: 0.5, t: 116).encode(into: &datagram)

        var decoder = GlideFrameDecoder()
        decoder.append(datagram)
        XCTAssertEqual(decoder.next(), .bind(session: 9))
        XCTAssertEqual(decoder.next(), .move(dx: 3.5, dy: -1.25, t: 100))
        XCTAssertEqual(decoder.next(), .move(dx: 2.0, dy: 0.5, t: 116))
        XCTAssertNil(decoder.next())
    }

    func testUnknownVariableMessageIsSkipped() {
        var data = Data()
        data.append(contentsOf: [0xFE, 3, 10, 20, 30]) // unknown variable tag
        GlideMessage.click(.left).encode(into: &data)

        var decoder = GlideFrameDecoder()
        decoder.append(data)
        XCTAssertEqual(decoder.next(), .click(.left))
        XCTAssertNil(decoder.next())
    }

    func testUnknownFixedTagResyncsBuffer() {
        var data = Data([0x7F, 0x01, 0x02])
        GlideMessage.click(.right).encode(into: &data)

        var decoder = GlideFrameDecoder()
        decoder.append(data)
        XCTAssertNil(decoder.next())

        // Subsequent clean frame decodes normally.
        decoder.append(GlideMessage.click(.left).wire)
        XCTAssertEqual(decoder.next(), .click(.left))
    }

    func testClockDeltaAcrossWrap() {
        let beforeWrap = GlideClock.stamp(16.380)
        let afterWrap = GlideClock.stamp(16.388)
        XCTAssertEqual(GlideClock.delta(from: beforeWrap, to: afterWrap), 0.008, accuracy: 0.0005)
        XCTAssertEqual(GlideClock.delta(from: afterWrap, to: beforeWrap), -0.008, accuracy: 0.0005)
    }

    func testMotionQuantizerPreservesSubPixelTotal() {
        var q = MotionQuantizer()
        var sumX: Float = 0
        var sumY: Float = 0
        for _ in 0..<100 {
            if let (qx, qy) = q.quantize(dx: 0.03, dy: -0.04) {
                sumX += qx
                sumY += qy
            }
        }
        // 100 * 0.03 = 3.0, 100 * -0.04 = -4.0; error must stay under 1/16 pt.
        XCTAssertEqual(sumX, 3.0, accuracy: 1.0 / GlideService.motionScale)
        XCTAssertEqual(sumY, -4.0, accuracy: 1.0 / GlideService.motionScale)
    }

    func testTextChunkingPreservesGraphemes() {
        let emoji = String(repeating: "👨‍👩‍👧‍👦", count: 20)
        let chunks = GlideMessage.textMessages(emoji)
        XCTAssertGreaterThan(chunks.count, 1)
        var rebuilt = ""
        for message in chunks {
            guard case let .text(part) = message else { return XCTFail("Expected .text") }
            XCTAssertLessThanOrEqual(part.utf8.count, 255)
            rebuilt += part
        }
        XCTAssertEqual(rebuilt, emoji)
    }
}
