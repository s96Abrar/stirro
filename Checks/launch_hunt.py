"""launch_hunt.py COPIES SECONDS: opens and quits the app over and over, COPIES at a time, and prints every crash."""
import json, os, pathlib, random, shutil, signal, subprocess, sys, tempfile, threading, time
sys.path.insert(0, 'scripts')
from crash_report import crash_report
copies, seconds = int(sys.argv[1]), int(sys.argv[2])
app = 'dist/Stirro.app/Contents/MacOS/Stirro'; tmux = shutil.which('tmux'); lock = threading.Lock(); runs = crashes = cycles = 0

def once(kill=None):
    root = pathlib.Path(tempfile.mkdtemp(prefix='hunt-')).resolve(); errors = root / 'stderr.log'
    env = {k: v for k, v in os.environ.items() if k not in ('TMUX', 'STY')}; env.update(STIRRO_VERIFY_PATH=str(root), NSUnbufferedIO='YES')
    code = None; began = time.monotonic()
    for launch in range(2):  # a first launch, then one that restores the workspace
        p = subprocess.Popen([app], env=env, stdout=subprocess.DEVNULL, stderr=open(errors, 'w')); start = time.monotonic()
        while p.poll() is None and not (root / 'shell-pid').exists() and time.monotonic() - start < 40: time.sleep(.05)
        if kill: time.sleep(1); os.kill(p.pid, kill)
        stay = time.monotonic() + random.uniform(.3, 2.5)
        while p.poll() is None and time.monotonic() < stay: time.sleep(.05)
        if p.poll() is not None:
            code = p.returncode
            with lock:
                print(f'\n=== {"TEST " if kill else ""}CRASH {code} on launch {launch + 1}, {time.monotonic() - start:.1f} s in\n{crash_report(p.pid, errors, 90)}', flush=True)
            break
        global cycles
        cycles += 'cycle detected' in errors.read_text(errors='replace')
        p.terminate(); p.wait(20)
    state = root / 'stirro-test-state.json'
    if state.exists():
        for tabs in json.loads(state.read_text()).get('tabs', {}).values():
            for tab in tabs:
                for pane in tab['panes']: subprocess.run([tmux, '-L', 'stirro', 'kill-session', '-t', '=stirro-' + pane['id']], capture_output=True)
    shutil.rmtree(root, ignore_errors=True)
    return code

once(signal.SIGTRAP)
end = time.monotonic() + seconds
def loop():
    global runs, crashes
    while time.monotonic() < end and crashes < 4:
        try: code = once()
        except Exception as problem: print('hunt problem', repr(problem), flush=True); continue
        with lock:
            runs += 1; crashes += code is not None
threads = [threading.Thread(target=loop) for _ in range(copies)]
[t.start() for t in threads]; [t.join() for t in threads]
print(f'RESULT {runs} pairs of launches, {crashes} crashes; {cycles} launches printed an AttributeGraph cycle')
