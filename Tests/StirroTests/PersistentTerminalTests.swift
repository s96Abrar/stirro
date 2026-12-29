import Foundation
import XCTest
@testable import Stirro

@MainActor
final class PersistentTerminalTests: XCTestCase {
    /// A terminal is built on the main thread. Events handled while a command runs there can build it again.
    func testWaitingForACommandHandlesNoOtherEvents() throws {
        var handled = false
        RunLoop.main.perform { handled = true }
        // Closes its output first, so that the wait for its exit is a real one.
        _ = try PersistentTerminal.run("/bin/sh", ["-c", "exec >&- 2>&-; sleep 0.3"])
        XCTAssertFalse(handled)
        let failing = try PersistentTerminal.run("/bin/sh", ["-c", "echo out; exit 3"])
        XCTAssertEqual(failing.status, 3)
        XCTAssertEqual(failing.output, "out\n")
    }
}
