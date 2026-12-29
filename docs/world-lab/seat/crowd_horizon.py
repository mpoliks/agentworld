"""Duration of a fixed commitment after a collision. No hosted decisions."""
from crowd_shift import first,compare
from copy import deepcopy
from itertools import product
from fractions import Fraction
from serve import E

def paths(w,shift,days):
    for priority in product((False,True),repeat=days):
        sim=deepcopy(w)
        people=list(sim.people.values())
        start=[p.has[E] for p in people]
        for day,reverse in enumerate(priority):
            for i in ((1,0) if reverse else (0,1)):
                plan=[dict(do='move',to='5,3')] if not day and shift[i] else []
                for action in plan+[dict(do='gather')]*(3-len(plan)):
                    assert not sim.act(people[i].name,action).startswith('Not done')
            sim.end_day()
            sim.audit()
        yield tuple(p.has[E]-s for p,s in zip(people,start))

def table(w,days):
    return {shift:tuple(Fraction(sum(seq),2**days) for seq in zip(*paths(w,shift,days)))
            for shift in product((0,1),repeat=2)}

def offline():
    w=first()
    for days in (1,2,3,4):
        t=table(w,days)
        if days==1: assert t==compare(w)
        assert t[1,0]==t[0,1][::-1]
        print(days,[tuple(map(float,p)) for p in t.values()],
              'move advantages',float(t[1,0][0]-t[0,0][0]),float(t[1,1][0]-t[0,1][0]))

if __name__=='__main__': offline()
