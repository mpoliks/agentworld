"""One-day synthetic delegation. No transport."""
from integrated import Desk
from forks import state
from journal import must_fail
from check_j17 import resolve
from check_j23 import choose
from serve import collect

if __name__=='__main__':
    for inherited in (False,True):
        d=Desk()
        d.start(inherited)
        g=d.day.game
        expected=collect(g.views[g.name])
        key,= [k for k,(_,acts) in d.day.routes.items() if acts==expected]
        ref=Desk()
        ref.start(inherited)
        resolve(ref,key)
        choose(d,'delegate')
        assert d.day.direct_plan()==expected and not d.day.mock.received
        assert d.render().count(b'<li>Gather</li>')==sum(a['do']=='gather' for a in expected)
        assert b'Delegated collector' in d.render()
        must_fail(lambda:choose(d,'count-1'))
        choose(d,'approve')
        choose(d,'resolve')
        assert d.day.controllers[g.name]=='delegated' and b'Authority expired' in d.render()
        assert ref.day.controllers[g.name]=='direct-fixture'
        assert d.day.execution_order==ref.day.execution_order
        assert state(d.day)==state(ref.day)
        assert d.day.mock.received==ref.day.mock.received==[d.ticket.body]
        for field in ('comparison','waiting','trace','history'):
            assert getattr(d,field) and getattr(d,field)==getattr(ref,field)
        must_fail(lambda:choose(d,'resolve'))
        print(inherited,key,'identical')
        d.start(inherited)
        before=state(d.day)
        choose(d,'delegate')
        old=d.token
        choose(d,'change')
        must_fail(lambda:d.choose(old,'approve'))
        choose(d,'delegate')
        choose(d,'approve')
        stale=d.token
        choose(d,'revoke')
        must_fail(lambda:d.choose(stale,'resolve'))
        assert state(d.day)==before and not d.day.mock.received and d.day.approved is None
        choose(d,'change')
        resolve(d,'wait')
        assert d.day.controllers[g.name]=='direct-fixture'
    d=Desk('timeout')
    before=state(d.day)
    resolve(d,'delegate')
    assert state(d.day)==before and d.stage=='stopped' and len(d.day.mock.received)==1
