"""Offline day-level checks using invented inputs only."""
from unittest.mock import patch
from forks import state
from journal import must_fail
from settlement import Day
from serve import Sandbox, collect


def reference():
    f=Day()
    g=f.game
    w=g.w
    orders={n:collect(v) for n,v in g.views.items() if n not in (g.name,f.seat)}
    orders[g.name]=[dict(do='remember',text='new_direct_note')]
    orders[f.seat]=[dict(do='remember',text='invented_reply')]
    names=list(w.people)
    w.rng.shuffle(names)
    for n in names:
        for action in orders[n]:
            result=w.act(n,action)
            if n==g.name:
                feedback=['remember · '+result]
    w.end_day()
    w.audit()
    g.open_day(feedback)
    return state(f)


for mode in ('refused','revoked','invalid','timeout','audit','ok'):
    f=Day(mode if mode in ('invalid','timeout') else 'ok')
    ticket=f.preview()
    initial=state(f)
    f.decide(ticket,allow=mode!='refused')
    if mode=='revoked':
        f.decide(ticket,allow=False)
    if mode in ('refused','revoked'):
        must_fail(lambda:f.settle(ticket))
        assert not f.records and not f.mock.received and f.status=='waiting'
    elif mode=='ok':
        assert f.settle(ticket)=={'mock':1,'direct-fixture':1,'collector':6}
        assert f.status=='settled' and f.game.w.day==2 and state(f)==reference()
        assert f.mock.received==[ticket.body] and b'new_direct_note' not in ticket.body
        assert f.game.w.people[f.seat].memory=='invented_reply'
        assert f.game.w.people[f.game.name].memory=='new_direct_note'
    else:
        expected={'timeout':TimeoutError,'invalid':ValueError,'audit':RuntimeError}[mode]
        try:
            if mode=='audit':
                with patch.object(Sandbox,'audit',side_effect=RuntimeError('fixture failure')):
                    f.settle(ticket)
            else:
                f.settle(ticket)
        except expected:
            pass
        else:
            raise AssertionError('failure ignored')
        assert f.status=='stopped' and not f.controllers
        assert f.records[1]['status']==dict(timeout='unresolved',invalid='invalid',audit='answered')[mode]
    if mode!='ok':
        assert state(f)==initial
    committed=state(f)
    must_fail(lambda:f.settle(ticket))
    assert state(f)==committed
    assert len(f.mock.received)==int(mode not in ('refused','revoked'))
print('J9 synthetic settlement checks passed')
