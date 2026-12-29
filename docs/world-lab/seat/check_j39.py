"""POSIX launcher checks for a clean export. Only interrupt our own child."""
from http.client import HTTPConnection
from pathlib import Path
from select import select
import signal
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from package_week import export


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob('*') if p.is_file()}


def page(port):
    c = HTTPConnection('127.0.0.1', port, timeout=3)
    try:
        c.request('GET', '/')
        r = c.getresponse()
        assert r.status == 200
        return r.read().decode()
    finally:
        c.close()


def check(folder):
    export(folder)
    before = snapshot(folder)
    assert 'start_week.py' in (folder / 'START.txt').read_text()
    cmd = [sys.executable, '-I', '-B', '-S', str(folder / 'start_week.py')]
    opts = dict(cwd=folder.parent, env={}, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True)
    with subprocess.Popen(cmd, **opts) as child:
        try:
            assert select([child.stdout], [], [], 6)[0]
            url = urlsplit(child.stdout.readline().strip())
            assert url.hostname == '127.0.0.1' and url.port
            first = page(url.port)
            assert 'Genesis' in first and '0 of 7' in first and 'No language model' in first
            second = subprocess.run(cmd + ['--port', str(url.port)], timeout=6, **opts)
            assert second.returncode == 2 and 'Port in use' in second.stderr
            assert first == page(url.port)
            child.send_signal(signal.SIGINT)
            _, err = child.communicate(timeout=6)
            assert child.returncode == 0 and not err
        finally:
            if child.poll() is None:
                child.kill()
    assert before == snapshot(folder)
    print('Fresh launch, occupied port, unchanged opening, clean interrupt and file parity passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        check(Path(tmp) / 'Seven mornings')
