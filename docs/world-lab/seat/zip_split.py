"""Portable split rehearsal. Test the extracted launcher before exclusive creation."""
from io import BytesIO
from pathlib import Path
import hashlib
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo
import check_j39
from package_week import ROOT, SEAT
from zip_week import FILES_ONLY

PREFIX = 'Seven mornings J49/'
EXTRA = 'common_orders review_once reviewed_week amount_week split_week check_j41 check_j47'
MEMBERS = sorted(FILES_ONLY + [str(SEAT / (x+'.py')) for x in EXTRA.split()])


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def build(rev):
    data = BytesIO()
    with ZipFile(data, 'w') as archive:
        for name in MEMBERS:
            if name == 'VERIFIED.txt':
                body = (rev+'\n').encode()
            else:
                path = SEAT/name if '/' not in name else Path(name)
                body = git('show', f'{rev}:{path}')
            if name == 'start_week.py':
                old = b'from participant import Week, service'
                assert body.count(old) == 1
                body = body.replace(old, b'from participant import service\n    from split_week import SplitWeek as Week')
            if name == 'START.txt':
                body += b"""
Giving energy is optional. Choose an amount and a nearby recipient.
At review you can add a different recipient within the remaining limit.
Check both amounts and the total before approval. A recipient can move
out of reach. Each transfer settles separately. Failed amounts stay
with you. This edition requires Python 3.10 or later.
"""
            item = ZipInfo(PREFIX+name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, body)
    return data.getvalue()


def main(dest):
    if not __debug__:
        raise RuntimeError('Assertions required')
    if dest.exists():
        raise FileExistsError(dest)
    rev = git('rev-parse', 'HEAD').decode().strip()
    data = build(rev)
    assert data == build(rev)
    with TemporaryDirectory() as tmp, ZipFile(BytesIO(data)) as archive:
        assert archive.namelist() == [PREFIX+n for n in MEMBERS]
        archive.extractall(tmp)
        folder = Path(tmp)/PREFIX
        for name in MEMBERS:
            assert (folder/name).read_bytes() == archive.read(PREFIX+name)
        subprocess.run([sys.executable, '-E', '-B', '-S', 'check_j47.py'],
                       cwd=folder/SEAT, env={}, check=True)
        page = check_j39.page

        def split_page(port):
            html = page(port)
            assert 'Choose amount' in html
            return html

        with patch.object(check_j39, 'export', lambda _: None), patch.object(check_j39, 'page', split_page):
            check_j39.check(folder)
    with dest.open('xb') as f:
        f.write(data)
    print(rev, len(MEMBERS), hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main(Path(sys.argv[1]))
