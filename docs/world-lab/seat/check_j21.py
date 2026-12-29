"""One fixed synthetic fixture. No HTTP or remote calls."""
from copy import deepcopy
from unittest.mock import patch
from integrated import Desk, E, continuation
from check_j17 import resolve
from journal import must_fail
from forks import state

if __name__=='__main__':
    for inherited in (False,True):
        ref=Desk()
        ref.start(inherited)
        start=deepcopy(ref.day.game)
        resolve(ref,'wait')
        assert ref.waiting is None
        w=ref.day.game.w
        expected={n:p.has[E] for n,p in w.people.items()}
        for key in ref.day.routes:
            d=Desk()
            d.start(inherited)
            resolve(d,key)
            assert d.waiting==expected and d.comparison is not None
            assert d.day.mock.received==[d.ticket.body]
            assert d.day.mock_orders==ref.day.mock_orders
            assert b'What if I had waited?' in d.render()
            n=w.people[d.day.game.name].name
            print(inherited,key,d.day.game.w.people[n].has[E]-expected[n])
        for order,rng in [((),w.rng.getstate()),(ref.day.execution_order,None)]:
            must_fail(lambda:continuation(deepcopy(start),[],order,tuple(w.trouble),rng,
                                          opening_state=ref.day.opening_state, fixed=(ref.day.seat,ref.day.mock_orders)))
    for fail_wait in (True,False):
        def selective(*args,**kwargs):
            if ('fixed' in kwargs)==fail_wait:
                raise ValueError('mismatch')
            return continuation(*args,**kwargs)
        with patch('integrated.continuation',side_effect=selective):
            d=Desk()
            resolve(d,key)
            assert (d.waiting is None)==fail_wait and (d.comparison is None)!=fail_wait
            assert (b'Waiting comparison unavailable' in d.render())==fail_wait
    d=Desk('timeout')
    before=state(d.day)
    resolve(d,key)
    assert d.waiting is None and state(d.day)==before and len(d.day.mock.received)==1
