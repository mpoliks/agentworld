"""J2 synthetic controller rehearsal. Never imported by the participant server."""
import json
import os
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from journal import digest, must_fail
from serve import Session, ROOT, collect, validate


class Rehearsal:
    def __init__(self, path, *, record=False, reopen=False):
        self.game = Session()
        if not record:
            if reopen:
                raise ValueError('recording disabled')
            self.db = sqlite3.connect(':memory:')
        else:
            folder = Path(path).resolve()
            if folder.is_relative_to(ROOT.resolve()):
                raise ValueError('choose a private location outside the project')
            if not reopen:
                folder.mkdir(mode=0o700)
            if folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
                raise ValueError('owner-only directory required')
            file = folder/'history.sqlite'
            if file.is_symlink():
                raise ValueError('unexpected link')
            self.db = sqlite3.connect(file.as_uri()+('?mode=rw' if reopen else '?mode=rwc'), uri=True)
        if not reopen:
            self.db.execute('CREATE TABLE days(day INTEGER PRIMARY KEY, entry TEXT, result TEXT)')
        self.history = []
        self.pending = False
        for day, text, result in self.db.execute('SELECT day,entry,result FROM days ORDER BY day'):
            if self.pending or day != self.game.w.day:
                raise ValueError('discontinuous history')
            if result is None:
                self.pending = True
                continue
            entry = json.loads(text)
            if entry['day'] != day or entry['source'] not in ('direct-fixture','collector'):
                raise ValueError('invalid provenance')
            self.game.advance(day, entry['acts'])
            if digest(self.game,entry) != result:
                raise ValueError('replay diverged')
            self.history.append(entry)

    def advance(self, day, source, acts=None):
        g = self.game
        if self.pending or day!=g.w.day or g.w.people[g.name].gone:
            raise ValueError('wrong day or unresolved decision')
        if source=='collector' and acts is None:
            acts=collect(g.views[g.name]) if g.name in g.views else []
        elif source!='direct-fixture' or acts is None:
            raise ValueError('wrong controller input')
        validate(acts)
        if acts and g.name not in g.views:
            raise ValueError('sleeping seat')
        entry=dict(day=day,source=source,acts=acts)
        text=json.dumps(entry,allow_nan=False)
        try:
            with self.db:
                self.db.execute('INSERT INTO days VALUES(?,?,NULL)',(day,text))
        except sqlite3.IntegrityError as exc:
            raise ValueError('day already reserved') from exc
        self.pending=True
        g.advance(day,acts)
        with self.db:
            self.db.execute('UPDATE days SET result=? WHERE day=?',(digest(g,entry),day))
        self.history.append(json.loads(text))
        self.pending=False


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'synthetic'
        direct=Rehearsal(path)
        assert not path.exists()
        a=Rehearsal(path,record=True)
        def load():
            return Rehearsal(path,record=True,reopen=True)
        stale=load()
        for day,source in enumerate(['direct-fixture','collector','direct-fixture'],1):
            acts=None if day==2 else [dict(do='remember',text=str(day))]
            a.advance(day,source,acts)
            direct.advance(day,'direct-fixture',a.history[-1]['acts'])
            a.db.close()
            a=load()
            assert digest(a.game,{})==digest(direct.game,{})
            assert a.history[-1]['source']==source
        must_fail(lambda: stale.advance(1,'collector'))
        must_fail(lambda: a.advance(4,'collector',[]))
        with a.db:
            a.db.execute("INSERT INTO days VALUES(4,'{}',NULL)")
        b=load()
        assert b.pending and b.game.w.day==4 and len(b.history)==3
        must_fail(lambda: b.advance(4,'collector'))
        for obj in [a,b,direct,stale]:
            obj.db.close()
        print('J2 synthetic checks passed')
