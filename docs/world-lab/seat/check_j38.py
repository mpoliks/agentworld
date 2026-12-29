"""Run participant checks inside a disposable export without starting a fixed port."""
from package_week import SEAT, export
from pathlib import Path
import subprocess
import sys
import tempfile

CHECK = """
from check_j26_http import Week, service, play, ThreadPoolExecutor
for inherited in (False, True):
    for choice in ('delegate', 'give', 'speak'):
        with service(0, two_days=True, desk_type=Week) as s, ThreadPoolExecutor(1) as pool:
            assert s.server_address[0]=='127.0.0.1'
            task=pool.submit(play,s,inherited,choice=='give',choice=='speak')
            s.serve_forever(poll_interval=.05)
            task.result()
            print('Passed', 'inherited' if inherited else 'Genesis', choice)
"""

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'week'
        export(dest)
        rev=(dest/'VERIFIED.txt').read_text().strip()
        test=SEAT/'check_j26_http.py'
        (dest/test).write_bytes(subprocess.check_output(
            ['git','show',f'{rev}:{test}'],cwd=Path(__file__).resolve().parent))
        subprocess.run([sys.executable,'-E','-B','-S','-c',CHECK],
                       cwd=dest/SEAT,env={},timeout=30,check=True)
