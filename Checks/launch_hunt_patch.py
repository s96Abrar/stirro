"""launch_hunt_patch.py OLD SLOW: puts the old way of waiting back, and makes the first question at launch slow to end."""
import pathlib, sys
p = pathlib.Path('Sources/Stirro/PersistentTerminal.swift'); s = p.read_text()
def sub(a, b):
    global s
    assert s.count(a) == 1, a; s = s.replace(a, b)
if sys.argv[1] == '1': sub('exited.wait()', 'process.waitUntilExit()')
if sys.argv[2] == '1': sub('run("/usr/bin/screen", ["-list", "grove-"])', 'run("/bin/sh", ["-c", "exec >&- 2>&-; sleep 0.5"])')
p.write_text(s)
