"""Exercise the local mock only. No actions applied to the world."""
import json
from consent import Fixture
from journal import must_fail

a = Fixture('left')
p = a.preview()
assert b'invented_mail' in p.body and b'invented_private' not in p.body
must_fail(lambda: a.dispatch(p))
a.decide(p,allow=False)
must_fail(lambda: a.dispatch(p))
a.decide(p,allow=True)
a.decide(p,allow=False)
must_fail(lambda: a.dispatch(p))
b = Fixture('right')
must_fail(lambda: b.decide(p,allow=True))
assert not b.mock.received
for attr in ('destination','model','branch'):
    old = getattr(a,attr)
    a.decide(p,allow=True)
    setattr(a,attr,'changed')
    must_fail(lambda: a.dispatch(p))
    setattr(a,attr,old)
a.decide(p,allow=True)
a.seat = list(a.game.views)[2]
must_fail(lambda: a.dispatch(p))
must_fail(a.preview)
a.seat = p.seat
a.decide(p,allow=True)
a.game.views[a.seat]['view'] += ' changed'
must_fail(lambda: a.dispatch(p))
new = a.preview()
a.decide(new,allow=True)
a.game.advance(1,[])
must_fail(lambda: a.dispatch(new))
assert not a.mock.received and not a.records

for mode,status in [('ok','answered'),('invalid','invalid'),('timeout','unresolved')]:
    f = Fixture('invented_branch',mode)
    ticket = f.preview()
    f.decide(ticket,allow=True)
    if mode=='ok':
        assert f.dispatch(ticket)[0]['text']=='invented_reply'
    elif mode=='invalid':
        must_fail(lambda: f.dispatch(ticket))
    else:
        try:
            f.dispatch(ticket)
        except TimeoutError:
            pass
        else:
            raise AssertionError('timeout ignored')
    must_fail(lambda: f.dispatch(ticket))
    must_fail(lambda: f.decide(f.preview(),allow=True))
    assert f.mock.received==[ticket.body] and f.game.w.day==1
    assert f.records[1]==dict(day=1,seat=f.seat,branch=f.branch,controller='mock',status=status)
    counts=f.public_counts()
    assert counts=={k:int(k==status) for k in ('answered','invalid','unresolved')}
    assert 'invented' not in json.dumps(counts)
print('J7 offline consent checks passed')
