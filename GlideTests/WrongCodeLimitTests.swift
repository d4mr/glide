import XCTest
import Network

final class WrongCodeLimitTests: XCTestCase {

    func testAnAddressGetsAFewWrongCodesThenOneEveryHalfMinute() {
        var limit = WrongCodeLimit()
        for _ in 0..<WrongCodeLimit.perAddress { XCTAssertNotNil(limit.begin(from: "a", now: 100)) }
        XCTAssertNil(limit.begin(from: "a", now: 100))
        XCTAssertNil(limit.begin(from: "a", now: 129))
        XCTAssertNotNil(limit.begin(from: "a", now: 131))
        XCTAssertNil(limit.begin(from: "a", now: 132))
        XCTAssertNotNil(limit.begin(from: "b", now: 132), "one address must not use up another's tries")
    }

    func testChangingAddressDoesNotGetPastTheSharedLimit() {
        var limit = WrongCodeLimit()
        let day = 86_400
        var guesses = 0
        for second in 0..<day {
            for i in 0..<3 where limit.begin(from: "\(second)-\(i)", now: Double(second)) != nil { guesses += 1 }
        }
        XCTAssertLessThanOrEqual(guesses, WrongCodeLimit.shared + day / Int(WrongCodeLimit.sharedRefill))
    }

    func testDroppedConnectionsCostNothing() {
        var limit = WrongCodeLimit()
        for i in 0..<500 {
            guard let attempt = limit.begin(from: "a", now: Double(i) / 100) else { return XCTFail("refused at \(i)") }
            limit.giveBack(attempt)
        }
    }

    func testAPairedPhoneStillGetsInWhileSomeoneElseGuesses() {
        var limit = WrongCodeLimit()
        limit.succeeded(limit.begin(from: "phone", now: 0)!)
        var i = 0
        while limit.begin(from: "guesser-\(i)", now: 1) != nil { i += 1 }
        XCTAssertEqual(i, WrongCodeLimit.shared)
        XCTAssertNil(limit.begin(from: "new phone", now: 1))
        XCTAssertNotNil(limit.begin(from: "phone", now: 1))
    }

    func testOnlyAFailedHandshakeCountsAsAWrongCode() {
        XCTAssertTrue(WrongCodeLimit.isWrongCode(.tls(-9846)))   // bad MAC, what a wrong key gives
        XCTAssertFalse(WrongCodeLimit.isWrongCode(.tls(errSSLClosedAbort)))
        XCTAssertFalse(WrongCodeLimit.isWrongCode(.posix(.ECONNRESET)))
        XCTAssertFalse(WrongCodeLimit.isWrongCode(nil))
    }

    func testAddressesIgnorePortAndInterface() {
        let v4 = NWEndpoint.hostPort(host: "192.168.1.5", port: 1)
        XCTAssertEqual(v4.address, NWEndpoint.hostPort(host: "192.168.1.5", port: 2).address)
        XCTAssertEqual(v4.address, NWEndpoint.hostPort(host: "::ffff:192.168.1.5", port: 2).address)
        XCTAssertEqual(NWEndpoint.hostPort(host: "fe80::1%en0", port: 1).address,
                       NWEndpoint.hostPort(host: "fe80::1", port: 1).address)
        XCTAssertNotEqual(v4.address, NWEndpoint.hostPort(host: "192.168.1.6", port: 1).address)
    }
}
