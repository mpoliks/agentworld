"""Perturb independent synthetic copies only."""
from copy import deepcopy
from unittest.mock import patch
from integrated import Desk, continuation
from participant import Participant
from harvest_trace import reconstruct
from local_fork import run
from forks import state
from check_j17 import resolve
from check_j23 import choose


def disturb(g,kind):
    altered=deepcopy(g)
    if kind=='order':
        altered.views=dict(reversed(list(g.views.items())))
        assert altered.views==g.views and tuple(altered.views)!=tuple(g.views)
    else:
        altered.w.rng.random()
    return altered


if __name__=='__main__':
    ref=Desk()
    ref.start(True)
    resolve(ref,'delegate')
    assert ref.trace and ref.comparison and ref.waiting and ref.history
    for kind in ('order','rng'):
        for target in ('wait','collector','trace'):
            def change_branch(game,*args,**kwargs):
                if ('fixed' in kwargs)==(target=='wait') and target!='trace':
                    game=disturb(game,kind)
                return continuation(game,*args,**kwargs)

            def change_trace(game,*args):
                return reconstruct(disturb(game,kind) if target=='trace' else game,*args)

            d=Desk()
            d.start(True)
            with patch('integrated.continuation',side_effect=change_branch), \
                 patch('integrated.harvest_trace.reconstruct',side_effect=change_trace):
                resolve(d,'delegate')
            assert state(d.day)==state(ref.day)
            assert d.day.mock.received==[d.ticket.body]
            assert (d.waiting is None)==(target=='wait')
            assert (d.comparison is None)==(target=='collector')
            assert (d.history is None)==(target=='collector')
            assert (d.trace is None)==(target=='trace')
        for target in ('selected','collector'):
            def change_run(game,actions,expected):
                if bool(actions)==(target=='collector'):
                    game=disturb(game,kind)
                return run(game,actions,expected)
            d=Participant(two_days=True)
            d.start(True)
            resolve(d,'delegate')
            choose(d,'next')
            expected=deepcopy(d.day)
            expected.game.advance(6,[])
            with patch('local_fork.run',side_effect=change_run):
                resolve(d,'wait')
            assert 'unavailable' in d.hypothetical and b'Your two decisions' in d.render()
            assert state(d.day)==state(expected)
    print('Six operator and four participant perturbations passed')
