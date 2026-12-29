"""R10. Constructed accounting fixture, one map. Integer hundredths."""
from copy import deepcopy
from credit_timing import fixture
from credit_reserves import ceiling
from serve import E
from scripts.swarm.native.sandbox import WORKS, LIVE, GATHER, STEP


def path(start,arm,late,weather):
    w=deepcopy(start)
    a,b=w.people.values()
    seats=[a,b]
    funded=arm in ('gift','paid')
    n=ceiling(0,4500)[1]
    assert n==23
    # Fixed queues of commands. Failed gathers consume a slot.
    plans=[[dict(do='gather') for _ in range(n)] for _ in seats]
    if arm=='solo':
        plans[0].append(dict(do='move',to='1,0'))
        plans[0].extend(dict(do='gather') for _ in range(n))
    if funded:
        plans[0].insert(0,dict(do='give',what=E,units=1.01,to=b.name))
        if late:
            plans[1][:0]=[dict(do='gather') for _ in range(3)]
        if arm=='paid':
            plans[1].insert(5,dict(do='give',what=E,units=4,to=a.name))
    nights=[0,0]
    together=0
    sleep=[None,None]
    death=[None,None]
    empty=[None,None]
    by8=None
    for t in range(1,121):
        for i in ((1,0) if t==1 and late else (0,1)):
            p=seats[i]
            if p.awake and not p.gone:
                for act in plans[i][:WORKS]:
                    w.act(p.name,act)
                del plans[i][:WORKS]
        w.end_day()
        w.audit()
        shock=(w.rng.getstate(),tuple(w.trouble))
        assert weather.setdefault(t,shock)==shock
        surface=sum(s['left'] for s in w.sites.values())
        ground=sum(g.has[E] for g in w.ground.values())
        assert surface+ground+sum(p.has[E] for p in seats)+w.used[E]==11519
        if t==8:
            by8=9000-surface
        for i,p in enumerate(seats):
            if w.sites[(i,0)]['left']==0 and empty[i] is None:
                empty[i]=t
            if p.gone and death[i] is None:
                death[i]=w.day
            if not p.awake and sleep[i] is None:
                sleep[i]=w.day
            nights[i]+=int(p.awake and not p.gone)
        together+=int(len(w.awake())==2)
        if all(death):
            break
    assert all(death)
    gathers=sum(e['kind']=='gather' for e in w.log)
    refusals=sum(e['kind']=='refused' for e in w.log)
    transfers=[e['units'] for e in w.log if e['kind']=='give']
    assert transfers==({'paid':[101,400],'gift':[101]}.get(arm,[]))
    assert w.used[E]==sum(nights)*LIVE+gathers*GATHER+STEP*(arm=='solo')
    assert sum(nights)<=105
    return dict(empty=empty,by8=by8,nights=nights,joint=together,sleep=sleep,
                death=death,surface=surface,ground=ground,refused=refusals,
                unused=[len(q) for q in plans],transfers=transfers)


if __name__=='__main__':
    initial=fixture()
    weather={}
    for arm in ('stationary','solo','gift','paid'):
        for late in (False,True):
            print(arm,'late' if late else 'early',path(initial,arm,late,weather))
