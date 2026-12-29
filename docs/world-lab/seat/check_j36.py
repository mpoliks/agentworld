"""Only synthetic local messages."""
from copy import deepcopy
from json import loads
from delayed_review import Delayed,BROADCAST
from forks import state
from journal import must_fail


def approve(d,role):
    d.decide(role,d.review(role),True)


def opening(**kwargs):
    d=Delayed(**kwargs)
    first=d.review('operator')
    assert BROADCAST.encode() not in first.body
    for role in ('local','operator'):
        approve(d,role)
    d.settle()
    previous=state(d._review._day)
    d.advance()
    assert state(d._review._day)==previous and d.review('local').plan==()
    must_fail(d.advance)
    must_fail(lambda:d.decide('local',first,True))
    return d,previous


if __name__=='__main__':
    d,_=opening(silent=True)
    assert d.disclosure is None and BROADCAST.encode() not in d.review('operator').body
    for role in ('local','operator'):
        approve(d,role)
    d.settle()
    d,previous=opening()
    f=d._review._day
    info=d.review('disclosure')
    assert info.day==2 and info.destination=='offline mock' and info.recipient==f.seat
    assert 'invented_reply' not in repr(info) and 'invented_reply' not in repr(d.review('local'))
    approve(d,'local')
    must_fail(lambda:d.review('operator'))
    must_fail(d.settle)
    must_fail(lambda:d.decide('disclosure',deepcopy(info),True))
    approve(d,'disclosure')
    old=d.review('operator')
    assert info.line in loads(old.body)['observation'].splitlines()
    approve(d,'operator')
    d.revoke('disclosure',info)
    must_fail(d.settle)
    must_fail(lambda:d.decide('disclosure',info,True))
    approve(d,'disclosure')
    must_fail(lambda:d.decide('operator',old,True))
    approve(d,'operator')
    must_fail(d.settle)
    approve(d,'local')
    d.settle()
    must_fail(d.settle)
    assert f.mock.received==[old.body] and f.game.w.day==3
    assert state(d._prior)==previous and len(d._prior.mock.received)==1
    for case in ('deny','destination','view','timeout','invalid'):
        d,previous=opening(mode=case if case in ('timeout','invalid') else 'ok')
        f=d._review._day
        approve(d,'local')
        if case=='deny':
            d.decide('disclosure',d.review('disclosure'),False)
            must_fail(lambda:d.review('operator'))
        else:
            approve(d,'disclosure')
            approve(d,'operator')
            if case=='destination':
                f.destination='changed'
            if case=='view':
                f.game.views[f.seat]['view']+='changed'
        try:
            d.settle()
        except (ValueError,TimeoutError):
            pass
        else:
            raise AssertionError('unsafe settlement')
        must_fail(d.settle)
        assert len(f.mock.received)==int(case in ('timeout','invalid'))
        assert state(d._prior)==previous and f.game.w.day==2
    print('Silent, delayed, denied, revoked, changed and failed paths passed')
