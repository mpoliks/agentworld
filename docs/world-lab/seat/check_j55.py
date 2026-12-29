"""Intervention wiring checks only. The two tails are explicitly scripted."""
from phase_review import matched, Sandbox, dumps
from scripts.swarm.native.sandbox import E, No

def offline():
    w=Sandbox(59312,people=2)
    a,b=w.people
    w.people[a].at,w.people[b].at=(3,3),(3,4)
    w.sites={(2,3):dict(what=E,left=4000,most=5000,deep=0,flow=0)}
    wait=dict(do='wait')
    gather=dict(do='gather')
    def choose(r):
        if r.phase=='first': return r,[gather if r.seat==a else wait]
        if r.seat==a and r.observation is not None:
            result=dict(r.observation)['result']
            if result.startswith('Not done'): return r,[dict(do='move',x=2,y=3),gather]
        return r,[wait,wait]

    before=dumps(w)
    for fee in (0,20):
        pair=matched(w,choose,fee)
        blind,shown=pair['blind'],pair['disclosed']
        assert blind.people[a].has[E]==2400-fee
        assert shown.people[a].has[E]==2672-fee
        assert blind.people[b].has[E]==shown.people[b].has[E]==2400-fee
        assert blind.rng.getstate()==shown.rng.getstate()
        assert blind.sites[2,3]['left']-shown.sites[2,3]['left']==300
        assert blind.day==shown.day==2 and dumps(w)==before
    try: matched(w,choose,2501)
    except No: pass
    else: raise AssertionError('unfunded charge accepted')
    assert dumps(w)==before

if __name__=='__main__': offline()
