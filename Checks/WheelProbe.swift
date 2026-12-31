// WheelProbe PID line|pixel|drag DELTA COUNT: sends real wheel (line) or trackpad (pixel) events to the middle of the
// terminal in the app's window, or drags COUNT steps of DELTA points to the right there (a click if DELTA is 0).
// Exits with 3 if macOS does not let this process send events.
import AppKit

let arguments = CommandLine.arguments
guard arguments.count == 5, let pid = Int32(arguments[1]), let delta = Int32(arguments[3]), let count = Int(arguments[4]) else { exit(2) }
let pixels = arguments[2] == "pixel"
guard CGPreflightPostEventAccess() else { exit(3) }
NSRunningApplication(processIdentifier: pid)?.activate()
usleep(300_000)
let windows = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
let frames = windows.filter { $0[kCGWindowOwnerPID as String] as? Int32 == pid }
    .compactMap { ($0[kCGWindowBounds as String] as? NSDictionary).flatMap { CGRect(dictionaryRepresentation: $0) } }
guard let frame = frames.max(by: { $0.width * $0.height < $1.width * $1.height }) else { exit(4) }
// The sidebar is on the left, so the middle of the terminal is right of the window's middle.
let point = CGPoint(x: frame.midX + frame.width * 0.2, y: frame.midY + 40)
let source = CGEventSource(stateID: .hidSystemState)
CGEvent(mouseEventSource: source, mouseType: .mouseMoved, mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
usleep(200_000)
if arguments[2] == "drag" {
    var at = point
    func send(_ type: CGEventType) {
        let event = CGEvent(mouseEventSource: source, mouseType: type, mouseCursorPosition: at, mouseButton: .left)
        event?.setIntegerValueField(.mouseEventClickState, value: 1)
        event?.post(tap: .cghidEventTap)
        usleep(30_000)
    }
    send(.leftMouseDown)
    for _ in 0..<(delta == 0 ? 0 : count) { at.x += CGFloat(delta); send(.leftMouseDragged) }
    send(.leftMouseUp)
    exit(0)
}
for step in 0..<count {
    guard let event = CGEvent(scrollWheelEvent2Source: source, units: pixels ? .pixel : .line, wheelCount: 1, wheel1: delta, wheel2: 0, wheel3: 0) else { exit(5) }
    event.location = point
    if pixels { event.setIntegerValueField(.scrollWheelEventScrollPhase, value: step == 0 ? 1 : 2) }
    event.post(tap: .cghidEventTap)
    usleep(16_000)
}
