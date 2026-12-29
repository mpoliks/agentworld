"""Private J54 rehearsal. Build only from committed, allowlisted source files."""
from io import BytesIO
from pathlib import Path
import hashlib
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo
import check_j39
from zip_split import MEMBERS as BASE, git, SEAT

SOURCE = '73cc8421c88104f63830ad7e51231528ce22f14c'
PREFIX = 'Seven mornings J54/'
EXTRA = 'receipt_week tile_status check_j26_http check_j46 check_j48 check_j52 check_j53'
MEMBERS = sorted(BASE + [str(SEAT/(x+'.py')) for x in EXTRA.split()])

def build(rev):
    buffer=BytesIO()
    with ZipFile(buffer,'w') as archive:
        for name in MEMBERS:
            path=SEAT/name if '/' not in name else Path(name)
            content=(rev+'\n').encode() if name=='VERIFIED.txt' else git('show',f'{rev}:{path}')
            if name=='start_week.py':
                old=b'from participant import Week, service'
                assert content.count(old)==1
                content=content.replace(old,b'from participant import service\n    from tile_status import TileWeek as Week')
            if name=='START.txt':
                content=content.replace(b'Python 3 installed (tested with 3.10.12)',b'Python 3.10 or later installed')
                content+=b"""
J54   /   Reading the map and your energy receipt

The current tile identifies where you stand. An empty site and a tile
with no site are different. The numbers refer to the displayed morning.

You can give up to one energy in total to one or two nearby neighbors.
Choose an amount and recipient. Add a second recipient during review.
Check the amounts before approving. Each transfer can succeed or fail
independently. You keep any amount that could not be sent.

After settlement, the energy receipt lists charges and gross receipts.
A refused transfer has no charge. Gathering from an empty site still
uses energy. Read the last line to see your next morning's balance.
Only the latest receipt is displayed. The rest of the replay remains
available during this session.
"""
            item=ZipInfo(PREFIX+name)
            item.create_system=3
            item.external_attr=0o100644<<16
            archive.writestr(item,content)
    return buffer.getvalue()

def main(dest):
    if not __debug__: raise RuntimeError('checks required')
    if dest.exists(): raise FileExistsError(dest)
    os.umask(0o077)
    rev=SOURCE
    data=build(rev)
    assert data==build(rev)
    with TemporaryDirectory() as tmp, ZipFile(BytesIO(data)) as archive:
        assert archive.namelist()==[PREFIX+n for n in MEMBERS]
        archive.extractall(tmp)
        folder=Path(tmp)/PREFIX
        before=check_j39.snapshot(folder)
        assert before=={Path(n):archive.read(PREFIX+n) for n in MEMBERS}
        for test in ('receipt_week','tile_status','check_j52','check_j53'):
            subprocess.run([sys.executable,'-E','-B','-S',test+'.py'],cwd=folder/SEAT,
                           env={},check=True,timeout=60)
        page=check_j39.page
        def verify(port):
            html=page(port)
            assert 'Choose amount' in html and 'Current tile (' in html
            assert 'Energy receipt' not in html
            return html
        with patch.object(check_j39,'export',lambda _:None),patch.object(check_j39,'page',verify):
            check_j39.check(folder)
        assert check_j39.snapshot(folder)==before
    with dest.open('xb') as f: f.write(data)
    assert data==dest.read_bytes()
    print(rev,len(MEMBERS),len(data),hashlib.sha256(data).hexdigest())

if __name__=='__main__': main(Path(sys.argv[1]))
