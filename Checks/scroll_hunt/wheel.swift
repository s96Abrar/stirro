// wheel PID line|pixel DELTA COUNT: real scroll events at the middle of the app's largest window.
import AppKit
let a = CommandLine.arguments, pid = Int(a[1])!, pixel = a[2] == "pixel", delta = Int32(a[3])!, count = Int(a[4])!
let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
let frames = list.filter { $0[kCGWindowOwnerPID as String] as? Int == pid }.compactMap { CGRect(dictionaryRepresentation: $0[kCGWindowBounds as String] as! CFDictionary) }
print("trusted", AXIsProcessTrusted(), "post", CGPreflightPostEventAccess(), "windows", frames)
print("front", list.prefix(4).map { ($0[kCGWindowOwnerName as String] ?? "?", $0[kCGWindowLayer as String] ?? "?") })
guard let frame = frames.max(by: { $0.width * $0.height < $1.width * $1.height }) else { print("no window"); exit(1) }
let point = CGPoint(x: frame.midX + frame.width * 0.2, y: frame.midY + 40)
let source = CGEventSource(stateID: .hidSystemState)
CGEvent(mouseEventSource: source, mouseType: .mouseMoved, mouseCursorPosition: point, mouseButton: .left)!.post(tap: .cghidEventTap)
usleep(200_000)
for step in 0..<count {
    let event = CGEvent(scrollWheelEvent2Source: source, units: pixel ? .pixel : .line, wheelCount: 1, wheel1: delta, wheel2: 0, wheel3: 0)!
    event.location = point
    if pixel { event.setIntegerValueField(.scrollWheelEventScrollPhase, value: step == 0 ? 1 : 2) }
    event.post(tap: .cghidEventTap); usleep(16_000)
}
