"""Offline J3 check. No HTTP service or external inference."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from rehearsal import Desk, page
from journal import must_fail, digest
from serve import collect

assert b'Memory only' in page(Desk())
with TemporaryDirectory() as root:
    path=Path(root)/'fixture'
    desk=Desk(path)
    html=page(desk)
    assert b'Recording actions' in html and b'/atlas' not in html and b'Unsaved' not in html
    script=html.split(b'<script>')[1].split(b'</script>')[0]
    subprocess.run(['node','--check'],input=script,check=True)
    direct={'source':'direct-fixture','plan':[]}
    delegate={'source':'collector'}
    must_fail(lambda: desk.advance(1,dict(delegate,plan=[])))
    desk.advance(1,direct)
    must_fail(lambda: desk.advance(1,delegate))
    g=desk.book.game
    expected=collect(g.views[g.name])
    desk.advance(2,delegate)
    assert desk.book.history[-1]['acts']==expected
    desk.advance(3,direct)
    signature=digest(g,{})
    desk.book.db.close()
    reopened=Desk(path,True)
    assert digest(reopened.book.game,{})==signature
    assert reopened.state()['sources']==['direct-fixture','collector','direct-fixture']
    with reopened.book.db:
        reopened.book.db.execute("INSERT INTO days VALUES(4,'{}',NULL)")
    reopened.book.db.close()
    pending=Desk(path,True)
    assert pending.state()['pending']
    must_fail(lambda: pending.advance(4,delegate))
    pending.book.db.close()
print('J3 offline checks passed')
