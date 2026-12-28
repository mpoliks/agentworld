"""Offline day-level checks using invented inputs only."""
from unittest.mock import patch
from forks import state
from journal import must_fail
from settlement import Day
from serve import Sandbox
from check_j9_reference import reference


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
        assert f.status=='settled' and f.game.w.day==2 and state(f)==state(reference())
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
