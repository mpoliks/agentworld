"""Matched collector controls on synthetic decisions only."""
from copy import deepcopy
from unittest.mock import patch
from participant import Participant
from serve import collect
from forks import state
from check_j17 import resolve
from check_j23 import choose
from check_j26 import clean
from journal import must_fail
from local_fork import compare,run


if __name__=='__main__':
    for inh in (False,True):
        for plan in ('wait','delegate','manual','give'):
            d=Participant(two_days=True)
            d.start(inh)
            resolve(d,'delegate')
            prior=state(d.day)
            choose(d,'next')
            g=d.previous.game
            expected=deepcopy(g)
            rule=collect(expected.views[expected.name])
            expected.advance(expected.w.day,rule)
            choose(d,'note')
            choose(d,'decline')
            assert b'Hypothetical' not in d.render()
            choose(d,'change')
            key=plan
            if plan=='manual':
                key,=[k for k,(_,a) in d.day.routes.items() if a==rule]
            if plan=='give':
                key=next(iter(d.day.targets))
            resolve(d,key)
            before=state(d.day)
            assert ('Identical orders' in d.hypothetical)==(plan in ('delegate','manual'))
            assert f"{expected.frames[-1]['energy']:.2f} energy" in d.hypothetical
            with patch('local_fork.run',side_effect=AssertionError):
                html=d.render().decode()
                clean(html)
                assert html==d.render().decode() and d.hypothetical in html
            assert before==state(d.day) and prior==state(d.previous)
            bad=deepcopy(g)
            bad.w.rng.random()
            must_fail(lambda:compare(bad,d.day,prior))
        def mismatch(*args):
            branch,order=run(*args)
            return branch,tuple(reversed(order)) if args[1] else order
        with patch('local_fork.run',side_effect=mismatch):
            d.start(inh)
            resolve(d,'wait')
            choose(d,'next')
            resolve(d,'wait')
            assert d.stage=='settled' and 'unavailable' in d.hypothetical
            assert b'Your two decisions' in d.render()
    print('Eight matched forks and both order mismatch checks passed')
