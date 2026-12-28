"""Crash tests for the disposable J9 fixture. No live input or transport."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory, gettempdir
from journal import digest
from settlement import Day


def reserve(db):
    with db:
        db.execute("INSERT INTO days(day,status) VALUES(1,'unresolved')")


def interrupt(stage):
    if (Path.cwd().parent != Path(gettempdir()).resolve() or
            not Path.cwd().name.startswith('j10-') or any(Path.cwd().iterdir())):
        raise ValueError('empty temporary fixture required')
    db = sqlite3.connect('day.sqlite')
    db.execute('CREATE TABLE days(day INTEGER PRIMARY KEY, status TEXT, actions TEXT, result TEXT)')
    f = Day()
    ticket = f.preview()
    f.decide(ticket,allow=stage!='refuse')
    if f.approved is None:
        os._exit(23)

    def cut(label):
        if label == stage:
            os._exit(23)

    original = f.dispatch
    answer = f.mock.answer

    def receipt(body):
        reply = answer(body)
        with open('mock.receipts','ab') as log:
            log.write(b'1')
            log.flush()
            os.fsync(log.fileno())
        cut('receipt')
        return reply

    def dispatch(preview):
        reserve(db)
        cut('reserve')
        plan = original(preview)
        with db:
            db.execute("UPDATE days SET status='answered',actions=? WHERE day=1",
                       (json.dumps(plan),))
        cut('answer')
        return plan

    f.mock.answer = receipt
    f.dispatch = dispatch
    f.settle(ticket)
    assert f.status=='settled' and f.game.w.day==2
    with db:
        db.execute("UPDATE days SET status='settled',result=? WHERE day=1",
                   (digest(f.game,f.controllers),))
    cut('commit')
    raise ValueError('unknown boundary')


def inspect(folder):
    db=sqlite3.connect((folder/'day.sqlite').as_uri()+'?mode=rw',uri=True)
    try:
        row=db.execute('SELECT status,actions,result FROM days WHERE day=1').fetchone()
        if row is None:
            return 'empty'
        status,actions,result=row
        try:
            reserve(db)
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError('duplicate reservation')
        assert status in ('unresolved','answered','settled')
        assert (actions is None)==(status=='unresolved')
        assert (result is not None)==(status=='settled')
        if actions is not None:
            assert json.loads(actions)==[dict(do='remember',text='invented_reply'),
                                         dict(do='wait'),dict(do='wait')]
        if status=='settled':
            # Verify only the committed synthetic outcome against a native reference.
            from check_j9_reference import reference
            f=reference()
            controllers={n:('direct-fixture' if n==f.game.name else
                            'mock' if n==f.seat else 'collector') for n in f.game.views}
            assert result==digest(f.game,controllers)
        return status
    finally:
        db.close()


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    if len(sys.argv)>1:
        interrupt(sys.argv[1])
    else:
        for stage,expected,count in [('refuse','empty',0),('reserve','unresolved',0),
                                     ('receipt','unresolved',1),('answer','answered',1),
                                     ('commit','settled',1)]:
            with TemporaryDirectory(prefix='j10-') as tmp:
                folder=Path(tmp).resolve()
                child=subprocess.run([sys.executable,Path(__file__).resolve(),stage],
                                     cwd=folder,timeout=10)
                assert child.returncode==23
                assert inspect(folder)==inspect(folder)==expected
                log=folder/'mock.receipts'
                assert (log.read_bytes() if log.exists() else b'')==b'1'*count
        print('J10 synthetic interruption checks passed')
