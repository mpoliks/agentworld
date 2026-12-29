"""Genesis and inheritance controls on the same invented fixture."""
from copy import deepcopy
from integrated import Desk
from forks import state
from journal import must_fail
from relocate import Sandbox, step
from serve import E
from check_j17 import resolve


def switch(d):
    token=d.token
    d.choose(token,'switch')
    must_fail(lambda:d.choose(token,'wait'))


if __name__=='__main__':
    w=Sandbox(55001,people=8)
    for _ in range(4):
        step(w,next(iter(w.people)))
    for plan in ('wait','note'):
        d=Desk()
        genesis=state(d.day)
        ticket=d.ticket
        switch(d)
        opening=state(d.day)
        assert not d.day.mock.received
        must_fail(lambda:d.day.decide(ticket,allow=True))
        switch(d)
        assert state(d.day)==genesis
        switch(d)
        assert state(d.day)==opening
        g=d.day.game
        assert g.w.day==5 and g.w.log==w.log and g.w.sites==w.sites
        assert g.w.rng.getstate()==w.rng.getstate() and g.w.trouble==w.trouble
        assert all(vars(p)==vars(w.people[n]) and not p.memory for n,p in g.w.people.items())
        assert d.ticket.day==5 and b'Observer summary' not in d.ticket.body
        control=deepcopy(g)
        control.advance(5,[] if plan=='wait' else [dict(do='remember',text='new_direct_note')])
        resolve(d,plan)
        assert d.day.game.w.day==6 and d.day.mock.received==[d.ticket.body]
        assert d.comparison=={n:p.has[E] for n,p in control.w.people.items()}
        assert [x.day for x,y in d.history]==[6,7,8]
        assert 'Days 6–8' in d.render().decode()
        must_fail(lambda:d.choose(d.token,'switch'))
    for mode in ('timeout','invalid'):
        d=Desk(mode)
        switch(d)
        before=state(d.day)
        resolve(d,'note')
        assert state(d.day)==before and d.stage=='stopped' and not d.history
        assert len(d.day.mock.received)==1
    print('J19 synthetic inheritance checks passed')
