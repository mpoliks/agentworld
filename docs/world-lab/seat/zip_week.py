"""J40. Build from committed files only. No fixed ports or server."""
from package_week import FILES, SEAT, export
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo
from io import BytesIO
import hashlib
import subprocess
import sys

PREFIX = 'Seven mornings'
FILES_ONLY = sorted([str(folder / (n+'.py')) for folder,names in FILES.items() for n in names]
                    + [str(SEAT/'S3.json'),'START.txt','start_week.py','VERIFIED.txt'])


def build(folder):
    export(folder)
    buf = BytesIO()
    with ZipFile(buf,'w') as archive:
        for name in FILES_ONLY:
            item = ZipInfo(PREFIX+'/'+name)
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item,(folder/name).read_bytes())
    return buf.getvalue()


def main(dest):
    if dest.exists():
        raise FileExistsError(dest)
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        data = build(base/'a')
        if data != build(base/'b'):
            raise RuntimeError('Archive mismatch')
        with ZipFile(BytesIO(data)) as archive:
            if archive.namelist()!=[PREFIX+'/'+s for s in FILES_ONLY]:
                raise RuntimeError('Unexpected archive member')
            archive.extractall(base)
        for name in FILES_ONLY:
            if (base/PREFIX/name).read_bytes() != (base/'a'/name).read_bytes():
                raise RuntimeError('Extraction mismatch')
        for script in ('check_j33.py','check_j34.py'):
            subprocess.run([sys.executable,'-I','-B','-S','-c',
                            "import sys,runpy;sys.path.insert(0,'.');runpy.run_path(sys.argv[1],run_name='__main__')",script],
                           env={},cwd=base/PREFIX/SEAT,check=True)
        with dest.open('xb') as f:
            f.write(data)
        print(len(FILES_ONLY),len(data),hashlib.sha256(data).hexdigest())


if __name__ == '__main__':
    main(Path(sys.argv[1]))
