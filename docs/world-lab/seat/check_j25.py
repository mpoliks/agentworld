"""Two-day in-memory continuity. No live sessions."""
from integrated import Desk
from forks import state
from journal import must_fail
from check_j17 import resolve
from check_j23 import choose

if __name__=='__main__':
    for inherited in (False,True):
        for first,second in [('delegate','wait'),('note','delegate')]:
            d=Desk(two_days=True)
            d.start(inherited)
            old=d.ticket
            resolve(d,first)
            prior=d.day
            end=state(prior)
            token=d.token
            choose(d,'next')
            assert d.previous is prior and d.day.game is not prior.game
            assert state(d.day)==end and d.ticket.day==old.day+1
            assert d.day.choice is None and d.day.approved is None and not d.day.mock.received
            assert b'invented_mail' not in d.ticket.body and b'receipt' in d.render()
            must_fail(lambda:d.choose(token,'next'))
            must_fail(lambda:d.day.decide(old,allow=True))
            for invalid in ('resolve','approve','switch','next'):
                must_fail(lambda:choose(d,invalid))
            resolve(d,second)
            assert d.day.game.w.day==old.day+2 and state(prior)==end
            assert d.day.mock.received==[d.ticket.body] and prior.mock.received==[old.body]
            assert d.day.controllers[d.day.game.name]==('delegated' if second=='delegate' else 'direct-fixture')
            assert d.comparison and d.history and not d.options()
            assert b'receipt' in d.render()
        for mode in ('timeout','invalid'):
            d=Desk(two_days=True)
            d.start(inherited)
            resolve(d,'delegate')
            end=state(d.day)
            choose(d,'next')
            d.day.mock.mode=mode
            resolve(d,'note')
            assert state(d.day)==state(d.previous)==end
            assert d.stage=='stopped' and not d.options() and b'First settlement retained' in d.render()
            assert len(d.day.mock.received)==1
    print('Four selected continuations and four failure checks passed')
