"""J1 synthetic local journal. Only scripted seat inputs. No model calls."""
import hashlib
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from serve import Session


def digest(session, entry):
    state = [entry, session.frames, session.w.log, session.w.trouble, session.w.rng.getstate()]
    return hashlib.sha256(json.dumps(state, sort_keys=True, allow_nan=False).encode()).hexdigest()


def recover(folder):
    s = Session()
    for path in sorted(folder.glob('*.settled')):
        record = json.loads(path.read_text())
        if (record['controller'] != 'script' or record['day'] != s.w.day
                or path.name != f'{s.w.day:08}.settled'):
            raise ValueError('unexpected day or controller')
        expected = record.pop('digest')
        s.advance(record['day'], record['acts'])
        if digest(s, record) != expected:
            raise ValueError('replay diverged')
    return s


def commit(folder, day, acts):
    s = recover(folder)
    if day != s.w.day or any(folder.glob('*.pending')):
        raise ValueError('stale or unresolved day')
    record = dict(day=day, controller='script', acts=acts)
    path = folder / f'{day:08}.pending'
    with path.open('x') as f:
        json.dump(record, f)
    s.advance(day, acts)
    record['digest'] = digest(s, record)
    path.write_text(json.dumps(record))
    path.rename(path.with_suffix('.settled'))
    return s


def must_fail(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('unsafe operation accepted')


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for day, acts in enumerate([[dict(do='move',to='4,0'),dict(do='gather')],
                                    [dict(do='remember',text='synthetic')],[]],1):
            original = commit(folder,day,acts)
        must_fail(lambda: commit(folder,3,[]))
        (folder/'00000004.pending').write_text('{}')
        must_fail(lambda: commit(folder,4,[]))
        a,b = recover(folder),recover(folder)
        assert digest(a,{}) == digest(b,{}) == digest(original,{})
        a.advance(4,[])
        b.advance(4,[])
        assert digest(a,{}) == digest(b,{})
        a.advance(5,[dict(do='remember',text='alternate')])
        b.advance(5,[])
        assert digest(a,{}) != digest(b,{})
        assert recover(folder).w.day==4
        file=folder/'00000002.settled'
        file.write_text(file.read_text().replace('synthetic','changed'))
        must_fail(lambda:recover(folder))
        print('J1 passed')
