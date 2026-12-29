import json, os, pathlib, shutil, subprocess, tempfile, time
root = pathlib.Path(tempfile.mkdtemp(prefix='hunt-')).resolve(); out = pathlib.Path('hunt-out'); out.mkdir()
subprocess.run('git init -q -b main . && git -c user.name=x -c user.email=x@x commit -q --allow-empty -m x', shell=True, cwd=root, check=True)
env = {k: v for k, v in os.environ.items() if k not in ('TMUX', 'STY', 'TMUX_PANE')}; env['STIRRO_VERIFY_PATH'] = str(root)
tmux = shutil.which('tmux')
def T(*a): return subprocess.run([tmux, '-L', 'stirro', *a], env=env, capture_output=True, text=True).stdout.strip()
def launch():
    p = subprocess.Popen(['dist/Stirro.app/Contents/MacOS/Stirro'], env=env); end = time.time() + 30
    while time.time() < end and not (root / 'shell-pid').exists(): time.sleep(.2)
    time.sleep(4)
    print(subprocess.run(['osascript', '-e', f'tell application "System Events" to set frontmost of (first process whose unix id is {p.pid}) to true'], capture_output=True, text=True)); time.sleep(1)
    return p
app = launch(); n = 0
def state(): return T('display-message', '-p', '-t', session, 'mode=#{pane_in_mode} pos=#{scroll_position}/#{history_size} alt=#{alternate_on} mouse=#{mouse_any_flag}')
def scroll(label, kind, delta, count):
    global n; n += 1
    log = root / 'hunt.log'; log.unlink(missing_ok=True)
    tool = subprocess.run(['./wheel', str(app.pid), kind, str(delta), str(count)], capture_output=True, text=True); time.sleep(1.2)
    print(f'\n### {n} {label}\n{tool.stdout.strip()}{tool.stderr}\nRESULT {state()}'); lines = log.read_text().splitlines() if log.exists() else ['(no event reached the app)']
    print('\n'.join(lines[:4] + ['...'] + [l for l in lines if l.startswith('tmux')][:6]), flush=True)
    subprocess.run(['screencapture', '-x', str(out / f'{n}.png')])
def run(line): T('send-keys', '-t', session, line, 'Enter'); time.sleep(1.2)
try:
    pane = json.loads((root / 'stirro-test-state.json').read_text()) if (root / 'stirro-test-state.json').exists() else {}
    session = '=' + T('list-sessions', '-F', '#{session_name}').splitlines()[0] + ':'; print(session, T('list-panes', '-a'), subprocess.run([tmux, '-V'], capture_output=True, text=True).stdout)
    run('clear; seq 1 500')
    scroll('wheel up', 'line', 3, 10); scroll('wheel down', 'line', -3, 20)
    scroll('trackpad up', 'pixel', 20, 40); scroll('trackpad far up', 'pixel', 300, 60); scroll('trackpad down', 'pixel', -400, 60)
    run("printf '\\033[?1000h\\033[?1006h'; cat -v"); scroll('inline program with mouse', 'line', 3, 10)
    T('send-keys', '-t', session, 'q'); T('send-keys', '-t', session, 'C-c'); run("printf '\\033[?1000l\\033[?1006l'; clear; seq 1 500 | less"); scroll('less, down', 'line', -3, 5)
    T('send-keys', '-t', session, 'q'); run('clear; seq 1 500')
    app.terminate(); app.wait(10); app = launch(); scroll('wheel up after a relaunch', 'line', 3, 10)
finally:
    app.kill(); T('kill-session', '-t', session.rstrip(':'))
