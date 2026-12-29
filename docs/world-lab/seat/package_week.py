"""Export a committed, allowlisted rehearsal and check it without starting a service."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

SEAT = Path('docs/world-lab/seat')
NATIVE = Path('scripts/swarm/native')
ROOT = Path(__file__).resolve().parents[3]
FILES = {
    SEAT: """participant local_map local_fork serve integrated preview settlement
             forks harvest_trace projection handoff journal slots consent
             check_j17 check_j23 check_j26 check_j33 check_j34""".split(),
    NATIVE: ['sandbox', 'world', 'problems'],
}


def export(dest):
    dest.mkdir(mode=0o700)
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)
    rev = git('rev-parse', 'HEAD').decode().strip()
    for folder, names in FILES.items():
        (dest / folder).mkdir(parents=True)
        for name in names:
            path = folder / (name + '.py')
            (dest / path).write_bytes(git('show', f'{rev}:{path}'))
    spec = SEAT / 'S3.json'
    (dest / spec).write_bytes(git('show', f'{rev}:{spec}'))
    for name in ('start_week.py', 'START.txt'):
        (dest / name).write_bytes(git('show', f'{rev}:{SEAT / name}'))
    for test in ('check_j33.py', 'check_j34.py'):
        subprocess.run([sys.executable, '-E', '-B', '-S', test],
                       cwd=dest / SEAT, env={}, check=True)
    (dest / 'VERIFIED.txt').write_text(rev + '\n')
    print('Verified', rev)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', nargs='?', type=Path)
    target = parser.parse_args().destination
    if target is None:
        with tempfile.TemporaryDirectory() as tmp:
            export(Path(tmp) / 'week')
    else:
        export(target)
