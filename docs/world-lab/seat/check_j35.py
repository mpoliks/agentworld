"""Synthetic permission checks. No transport or active desk."""
from copy import deepcopy
from dual_review import Rehearsal
from forks import state
from journal import must_fail
from check_j9_reference import reference


def both(r):
    r.decide('local',r.local,True)
    r.decide('operator',r.operator,True)


if __name__=='__main__':
    for first,second in [('operator','local'),('local','operator')]:
        r=Rehearsal()
        r.edit(r.local,'note')
        assert 'invented_private' in r.local.observation and 'invented_mail' not in repr(r.local)
        assert b'invented_mail' in r.operator.body
        assert b'invented_private' not in r.operator.body and b'new_direct_note' not in r.operator.body
        must_fail(r.settle)
        must_fail(lambda:r.decide(first,getattr(r,second),True))
        must_fail(lambda:r.decide(first,deepcopy(getattr(r,first)),True))
        r.decide(first,getattr(r,first),True)
        must_fail(r.settle)
        assert not r._day.mock.received
        r.decide(second,getattr(r,second),True)
        assert r.settle()==tuple(reference().game.frames[-1]['feedback'])
        assert state(r._day)==state(reference())
        must_fail(r.settle)
        assert r._day.mock.received==[r.operator.body]
        r=Rehearsal()
        both(r)
        old=r.local,r.operator
        r.revoke(first,getattr(r,first))
        must_fail(r.settle)
        for role,ticket in zip(('local','operator'),old):
            must_fail(lambda:r.decide(role,ticket,True))
        both(r)
        r.edit(r.local,'wait')
        must_fail(r.settle)
        both(r)
        r.decide(first,getattr(r,first),False)
        must_fail(r.settle)
        assert not r._day.mock.received
    for field in ('destination','branch','model','choice','view','order','rng'):
        r=Rehearsal()
        both(r)
        f=r._day
        if field=='view':
            f.game.views[f.seat]['view']+='changed'
        elif field=='order':
            f.game.views=dict(reversed(list(f.game.views.items())))
        elif field=='rng':
            f.game.w.rng.random()
        else:
            setattr(f,field,'note')
        must_fail(r.settle)
        assert r.status=='stopped' and not f.mock.received
    for mode,error in [('timeout',TimeoutError),('invalid',ValueError)]:
        r=Rehearsal(mode)
        before=state(r._day)
        both(r)
        try:
            r.settle()
        except error:
            pass
        else:
            raise AssertionError('unexpected delivery')
        must_fail(r.settle)
        assert r.status=='stopped' and state(r._day)==before and len(r._day.mock.received)==1
    print('Both approval orders, revocations, seven mutations and two failed deliveries passed')
