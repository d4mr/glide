import CoreGraphics
import XCTest

final class HeldModifiersTests: XCTestCase {

    func testNoKeyDownMeansNoFlags() {
        XCTAssertEqual(HeldModifiers.flags { _ in false }, [])
    }

    func testEitherSideOfAModifierCounts() {
        let expected: [(CGKeyCode, CGEventFlags)] = [
            (55, .maskCommand), (54, .maskCommand),
            (56, .maskShift), (60, .maskShift),
            (58, .maskAlternate), (61, .maskAlternate),
            (59, .maskControl), (62, .maskControl),
            (63, .maskSecondaryFn),
        ]
        for (code, flag) in expected {
            XCTAssertEqual(HeldModifiers.flags { $0 == code }, flag, "key \(code)")
        }
    }

    func testArrowKeyOfASwipeIsNotAModifier() {
        XCTAssertEqual(HeldModifiers.flags { $0 == 123 || $0 == 124 }, [])
    }

    /// Setting the flags has to replace a stale ⌃, not add to it.
    func testClickLosesAStaleControl() throws {
        let click = try XCTUnwrap(CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown,
                                          mouseCursorPosition: .zero, mouseButton: .left))
        click.flags = .maskControl
        click.flags = HeldModifiers.flags { _ in false }
        XCTAssertFalse(click.flags.contains(.maskControl))
        XCTAssertEqual(click.type, .leftMouseDown)
    }
}
