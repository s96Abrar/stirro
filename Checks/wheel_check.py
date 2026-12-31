"""Send real mouse events to the actual .app: the wheel and trackpad scroll in tmux, and a drag copies. Moves the pointer."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

repo = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo / 'scripts'))
from crash_report import crash_report

app = repo / 'dist' / 'Stirro.app' / 'Contents' / 'MacOS' / 'Stirro'
probe = repo / 'build' / 'checks' / 'wheel-probe'
tmux = shutil.which('tmux') or next((p for p in ['/opt/homebrew/bin/tmux', '/usr/local/bin/tmux'] if os.access(p, os.X_OK)), None)
assert tmux, 'Install tmux with brew install tmux'
root = pathlib.Path(tempfile.mkdtemp(prefix='stirro-wheel-')).resolve()
env = {k: v for k, v in os.environ.items() if k not in ['STY', 'TMUX', 'TMUX_PANE', 'TMUX_TMPDIR']}
env['STIRRO_VERIFY_PATH'] = str(root)
errors = root / 'stderr.log'
process = session = clipboard = None


def tmux_run(*args):
    return subprocess.run([tmux, '-L', 'stirro', *args], env=env, capture_output=True, text=True).stdout.strip()


def pane(variable):
    return tmux_run('display-message', '-p', '-t', f'={session}:', '#{' + variable + '}')


def position():
    return int(pane('scroll_position') or 0)


def wait_for(predicate, message):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        assert process.poll() is None, f'Stirro exited: {process.returncode}\n{crash_report(process.pid, errors)}'
        if predicate(): return
        time.sleep(.1)
    raise AssertionError(f'{message} (in mode {pane("pane_in_mode")}, at {position()} of {pane("history_size")}, mouse option {tmux_run("show-options", "-gv", "mouse")})')


def run(command):
    tmux_run('send-keys', '-t', f'={session}:', command, 'Enter')


def wheel(unit, delta, count):
    status = subprocess.run([str(probe), str(process.pid), unit, str(delta), str(count)]).returncode
    if status == 3 and not os.environ.get('CI'):
        print('skip       wheel_check (allow this terminal under Privacy & Security > Accessibility)')
        raise SystemExit(0)
    assert status == 0, f'The wheel events could not be sent ({status})'


def copied():
    return subprocess.run(['pbpaste'], capture_output=True).stdout


def set_clipboard(data):
    subprocess.run(['pbcopy'], input=data, check=True)


try:
    process = subprocess.Popen([str(app)], env=env, stdout=subprocess.DEVNULL, stderr=open(errors, 'w'))
    wait_for((root / 'shell-pid').exists, 'No terminal')
    wait_for((root / 'stirro-runtime.json').exists, 'No window')
    state = json.loads((root / 'stirro-test-state.json').read_text())
    session = 'stirro-' + next(iter(state['tabs'].values()))[0]['panes'][0]['id']
    run('clear; seq 1 500')
    wait_for(lambda: int(pane('history_size') or 0) > 400, 'No history')
    wheel('line', 3, 5)
    wait_for(lambda: position() > 3, 'The wheel does not scroll back')
    wheel('pixel', 400, 60)
    wait_for(lambda: position() == int(pane('history_size')), 'The trackpad does not reach the oldest line')
    wheel('pixel', -400, 60)
    wait_for(lambda: pane('pane_in_mode') == '0', 'Scrolling down does not return to the prompt')
    # Dragging over text copies it; a click does not.
    clipboard = copied()
    set_clipboard(b'before')
    run('clear; yes "$(printf "word%.0s" {1..40})" | head -200')
    wait_for(lambda: tmux_run('capture-pane', '-p', '-t', f'={session}:').count('wordword') > 5, 'No text to select')
    time.sleep(.5)
    wheel('drag', 0, 0)
    time.sleep(.5)
    assert copied() == b'before', f'A click changed the clipboard to {copied()}'
    time.sleep(.5)
    wheel('drag', 10, 12)
    wait_for(lambda: copied() != b'before', 'Selecting text does not copy it')
    assert 8 < len(copied()) < 40 and copied() in b'word' * 40, f'The wrong text was copied: {copied()}'
    # A program that asks for the mouse gets the wheel itself (button 64 is up).
    run("clear; printf '\\033[?1000h\\033[?1006h'; cat -v")
    wait_for(lambda: pane('mouse_any_flag') == '1', 'The program did not ask for the mouse')
    time.sleep(.5)
    wheel('line', 3, 2)
    wait_for(lambda: '^[[<64;' in tmux_run('capture-pane', '-p', '-t', f'={session}:'), 'The program does not get the wheel')
    set_clipboard(b'before')
    wheel('drag', 10, 12)
    wait_for(lambda: '^[[<0;' in tmux_run('capture-pane', '-p', '-t', f'={session}:'), 'The program does not get the click')
    time.sleep(.5)
    assert copied() == b'before', f'A drag for the program changed the clipboard to {copied()}'
    print('PASS: a drag copies the selected text; wheel and trackpad scroll a persistent terminal to its oldest line and back; a program that asks for the mouse gets both itself')
finally:
    if clipboard is not None: set_clipboard(clipboard)
    if process is not None and process.poll() is None:
        process.terminate()
        process.wait(timeout=10)
    if session: tmux_run('kill-session', '-t', '=' + session)
    shutil.rmtree(root, ignore_errors=True)
