import AppKit
import XCTest
@testable import Stirro

@MainActor
final class CopyOnSelectionTests: XCTestCase {
    private var view: StirroTerminalView!
    private var window: NSWindow!
    private var saved: Any?
    private let pasteboard = NSPasteboard(name: NSPasteboard.Name("stirro-test-" + UUID().uuidString))

    override func setUp() async throws {
        saved = UserDefaults.standard.object(forKey: StirroTerminalView.copyOnSelectionKey)
        UserDefaults.standard.removeObject(forKey: StirroTerminalView.copyOnSelectionKey)
        view = StirroTerminalView(frame: NSRect(x: 0, y: 0, width: 800, height: 400))
        view.selectionPasteboard = pasteboard
        window = NSWindow(contentRect: view.frame, styleMask: [.titled], backing: .buffered, defer: true)
        window.isReleasedWhenClosed = false
        window.contentView = view
        view.feed(text: String(repeating: String(repeating: "word", count: 10) + "\r\n", count: 60))
        pasteboard.clearContents()
        pasteboard.setString("before", forType: .string)
    }
    override func tearDown() async throws {
        UserDefaults.standard.set(saved, forKey: StirroTerminalView.copyOnSelectionKey)
        pasteboard.releaseGlobally()
        window.close()
    }

    private func event(_ type: NSEvent.EventType, x: CGFloat, clicks: Int) -> NSEvent {
        NSEvent.mouseEvent(with: type, location: NSPoint(x: x, y: 200), modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime,
                           windowNumber: window.windowNumber, context: nil, eventNumber: 1, clickCount: clicks, pressure: 1)!
    }
    private func drag() {
        view.mouseDown(with: event(.leftMouseDown, x: 20, clicks: 1))
        view.mouseDragged(with: event(.leftMouseDragged, x: 80, clicks: 1))
        view.mouseUp(with: event(.leftMouseUp, x: 120, clicks: 1))
    }
    private func click(_ count: Int) {
        view.mouseDown(with: event(.leftMouseDown, x: 40, clicks: count))
        view.mouseUp(with: event(.leftMouseUp, x: 40, clicks: count))
    }
    private var copied: String? { pasteboard.string(forType: .string) }

    func testDraggingAndDoubleClickingCopy() throws {
        drag()
        let text = try XCTUnwrap(copied)
        XCTAssertTrue(text.count > 3 && String(repeating: "word", count: 10).contains(text), text)
        click(2)
        XCTAssertEqual(copied, String(repeating: "word", count: 10))
    }

    func testAClickKeepsTheClipboard() {
        click(1)
        XCTAssertEqual(copied, "before")
    }

    func testTheSettingTurnsItOff() {
        UserDefaults.standard.set(false, forKey: StirroTerminalView.copyOnSelectionKey)
        drag()
        XCTAssertTrue(view.selectionActive)
        XCTAssertEqual(copied, "before")
    }

    func testAClickForAProgramDoesNotCopyAnOlderSelection() {
        drag()
        view.feed(text: "\u{1b}[?1000h\u{1b}[?1006h")
        pasteboard.clearContents()
        pasteboard.setString("before", forType: .string)
        click(1)
        XCTAssertTrue(view.selectionActive) // the click went to the program
        XCTAssertEqual(copied, "before")
    }
}
