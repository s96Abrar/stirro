import pathlib
p = pathlib.Path('Sources/Stirro/StirroTerminalView.swift'); s = p.read_text()
def sub(a, b):
    global s
    assert s.count(a) == 1, a; s = s.replace(a, b)
sub('            guard let content = event.window?.contentView,', '''            huntLog("event window=\\(event.window != nil) precise=\\(event.hasPreciseScrollingDeltas) dy=\\(event.scrollingDeltaY) at=\\(event.locationInWindow)")
            guard let content = event.window?.contentView,''')
sub('            while let view = hit, !(view is StirroTerminalView)', '''            var chain: [String] = [], step = hit
            while let view = step { chain.append(String(describing: type(of: view)).prefix(40).description); step = view.superview }
            huntLog("hit=\\(chain.prefix(6))")
            while let view = hit, !(view is StirroTerminalView)''')
sub('        guard tmuxSession != nil, let input', '''        let seen = terminalInputStateSnapshot()
        huntLog("session=\\(tmuxSession ?? "nil") alternate=\\(String(describing: seen?.isAlternateBuffer)) mouse=\\(String(describing: seen?.mouseMode)) rows=\\(String(describing: seen?.dimensions.rows)) height=\\(bounds.height)")
        guard tmuxSession != nil, let input''')
sub('        scrolling = true\n', '        scrolling = true\n        huntLog("tmux scroll \\(whole)")\n')
s += '''
func huntLog(_ text: String) {
    guard let path = ProcessInfo.processInfo.environment["STIRRO_VERIFY_PATH"], let file = fopen(path + "/hunt.log", "a") else { return }
    fputs(text + "\\n", file); fclose(file)
}
'''
p.write_text(s)
