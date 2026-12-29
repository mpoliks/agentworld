"""Small deterministic counterexample check for simulation matching."""
from copy import deepcopy
from random import Random
import sys
from participant import Participant
from forks import state
from check_j17 import resolve
from check_j23 import choose
from journal import must_fail
from local_fork import compare,run


class Draws(Random):
    def getrandbits(self,k):
        value=super().getrandbits(k)
        self.draws.append((k,value))
        return value


def shuffle_only(game):
    rng=Draws(0)
    rng.setstate(game.w.rng.getstate())
    rng.draws=[]
    names=list(game.views)
    rng.shuffle(names)
    return tuple(names),rng.getstate(),rng.draws


if __name__=='__main__':
    print(sys.implementation.name,sys.version.split()[0])
    for inherited in (False,True):
        d=Participant(two_days=True)
        d.start(inherited)
        resolve(d,'delegate')
        choose(d,'next')
        g=d.previous.game
        shifted=deepcopy(g)
        shifted.w.rng.random()
        assert g.w.rng.getstate()!=shifted.w.rng.getstate()
        a,b=shuffle_only(g),shuffle_only(shifted)
        print('morning',g.w.day,'same order',a[0]==b[0],'same RNG after shuffle',a[1]==b[1])
        print('draws',len(a[2]),len(b[2]),'first two',a[2][:2],'same suffix',a[2][2:]==b[2])
        for plan in ('wait','delegate',next(iter(d.day.targets))):
            d.day.choice=plan
            commands=d.day.direct_plan()
            original,order=run(g,commands)
            affected,changed=run(shifted,commands)
            assert order==a[0] and changed==b[0]
            reference=deepcopy(d.previous)
            reference.game.advance(g.w.day,commands)
            assert state(original)==state(reference)
            original.record=d.day.decision()
            compare(g,original,state(d.previous))
            must_fail(lambda:compare(shifted,original,state(d.previous)))
            print(plan,'weather',original.game.w.trouble==affected.game.w.trouble,
                  'complete endpoint',state(original)==state(affected))
