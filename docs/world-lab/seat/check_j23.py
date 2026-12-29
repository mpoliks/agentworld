"""One map. Matched synthetic prefixes only."""
from integrated import Desk
from forks import state
from journal import must_fail
from check_j17 import resolve
from serve import E


def choose(d,choice):
    d.choose(d.token,choice)


if __name__=='__main__':
    for inherited in (False,True):
        full=Desk()
        full.start(inherited)
        for key in list(full.day.routes):
            full.start(inherited)
            opening=state(full.day)
            resolve(full,key)
            f=full.day
            n=f.game.name
            for count in range(1,f.maximum()):
                d=Desk()
                d.start(inherited)
                choose(d,key)
                stale=d.token
                choose(d,f'count-{count}')
                must_fail(lambda:d.choose(stale,'approve'))
                must_fail(lambda:choose(d,'count-0'))
                must_fail(lambda:choose(d,'count-4'))
                a=d.day
                assert state(a)==opening and not a.mock.received
                assert a.plan_label() in d.render().decode()
                assert a.direct_plan()==f.direct_plan()[:3-f.maximum()+count]
                choose(d,'approve')
                must_fail(lambda:choose(d,f'count-{f.maximum()}'))
                choose(d,'resolve')
                assert a.mock.received==f.mock.received==[d.ticket.body]
                assert a.mock_orders==f.mock_orders and d.trace and d.waiting==full.waiting
                assert a.execution_order==f.execution_order
                assert a.game.w.trouble==f.game.w.trouble
                assert a.game.w.rng.getstate()==f.game.w.rng.getstate()
                assert a.game.frames[-1]['feedback']==f.game.frames[-1]['feedback'][:len(a.direct_plan())]
                end=a.game.w.people[n].has[E]
                print(inherited,key,count,end-d.waiting[n],end-f.game.w.people[n].has[E])
    d=Desk('timeout')
    before=state(d.day)
    for act in (key,'count-1','change',key):
        choose(d,act)
    assert d.day.attempts==d.day.maximum()
    for act in ('count-1','approve','resolve'):
        choose(d,act)
    assert d.stage=='stopped' and before==state(d.day) and len(d.day.mock.received)==1
