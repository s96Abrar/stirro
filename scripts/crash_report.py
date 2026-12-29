"""Reads the report macOS writes when the app crashes, so a failed launch check says where it stopped."""
import json
import pathlib
import time

REPORTS = [pathlib.Path(p) / 'Library' / 'Logs' / 'DiagnosticReports' for p in (pathlib.Path.home(), '/')]


def summarize(text):
    """The reason and the crashed thread's frames from an .ips report: one JSON header line, then a JSON body."""
    body = json.loads(text.split('\n', 1)[1])
    images = body.get('usedImages', [])
    lines = [f"Crash report: {body.get('exception', {})} {body.get('termination', {})}"]
    lines += [f'  {image}: {message}' for image, messages in body.get('asi', {}).items() for message in messages]
    thread = next((t for t in body.get('threads', []) if t.get('triggered')), {})
    lines.append(f"Crashed thread: {thread.get('name') or thread.get('queue') or 'unnamed'}")
    for frame in thread.get('frames', []):
        index = frame.get('imageIndex', -1)
        image = images[index].get('name', '?') if 0 <= index < len(images) else '?'
        source = f" ({frame['sourceFile']}:{frame.get('sourceLine', '?')})" if 'sourceFile' in frame else ''
        lines.append(f"  {image}  {frame.get('symbol', hex(frame.get('imageOffset', 0)))} + {frame.get('symbolLocation', 0)}{source}")
    if thread.get('recursionInfoArray'): lines.append(f"  Frames left out by macOS: {thread['recursionInfoArray']}")
    return '\n'.join(lines)


def crash_report(pid, errors=None, timeout=60):
    """What the process `pid` wrote to the file `errors`, and its report's summary. macOS writes the report
    seconds after the crash, later on a busy machine."""
    said = pathlib.Path(errors).read_text(errors='replace').strip()[-2000:] if errors else ''
    return f'Error output: {said or "none"}\n{report(pid, timeout)}'


def report(pid, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        found = [path for folder in REPORTS for path in folder.glob('Stirro*.ips')]
        for path in sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)[:5]:
            try:
                text = path.read_text(errors='replace')
                if json.loads(text.split('\n', 1)[1]).get('pid') == pid:
                    return summarize(text)
            except (OSError, ValueError, IndexError):
                pass  # still being written
        time.sleep(0.5)
    present = [path.name for folder in REPORTS if folder.is_dir() for path in folder.iterdir()]
    return f'No crash report for process {pid} within {timeout} s; reports there: {present}'
