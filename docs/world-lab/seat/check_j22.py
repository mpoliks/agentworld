"""J22. Offline only."""
from copy import deepcopy
from unittest.mock import patch
from integrated import Desk
from harvest_trace import reconstruct
from check_j17 import resolve
from forks import state
from journal import must_fail
from serve import E

if __name__=='__main__':
    d=Desk()
    for inherited in (False,True):
        d.start(inherited)
        for key in list(d.day.routes):
            d.start(inherited)
            opening=deepcopy(d.day.game)
            assert b'Observer replay' not in d.render()
            resolve(d,key)
            settled=state(d.day)
            (start,gross,cost,subtotal),night,at,rows=d.trace
            assert start+gross-cost-night==d.day.game.w.people[opening.name].has[E]
            assert sum(r[3] for r in rows if r[0]==opening.name)==gross
            assert all(a[4]==b[2] for a,b in zip(rows,rows[1:]))
            if key=='site-4-0':
                print(inherited,d.trace)
            assert b'Observer replay' in d.render()
            opening.frames[0]['feedback']=['test-only']
            must_fail(lambda:reconstruct(opening,d.day,d.day.direct_plan()))
            assert state(d.day)==settled and d.day.mock.received==[d.ticket.body]
    with patch('harvest_trace.reconstruct',side_effect=ValueError):
        d=Desk()
        resolve(d,key)
        assert d.waiting and d.comparison and b'reconstruction unavailable' in d.render()
    d=Desk('timeout')
    before=state(d.day)
    resolve(d,key)
    assert d.trace is None and state(d.day)==before
