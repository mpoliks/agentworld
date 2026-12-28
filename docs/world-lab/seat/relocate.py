"""R1 synthetic control. All energy measurements in hundredths."""
from copy import deepcopy
from itertools import product
from statistics import mean
from serve import E, SEE, Sandbox, observe, collect, dist


def route(o):
    home=o['at']
    sites={s['at'] for s in o['sites'] if s['what']==E}
    if home not in sites or len(sites)<2:
        return None
    other=min(sites-{home},key=lambda p:(dist(p,home),p))
    points=[p for p in product(range(o['size']),repeat=2)
            if 0<dist(p,home)==dist(p,other)<=SEE]
    if points:
        return home,min(points,key=lambda p:(dist(p,home),p)),other


def step(w,me,policy='continue',path=None):
    views={p.name:observe(w,p.name) for p in w.awake()}
    assert len(views)==8
    orders={n:collect(o) for n,o in views.items()}
    if policy!='continue' and w.day<=12:
        orders[me]=[]
        if policy!='wait' and w.day in (11,12):
            dest=path[1 if w.day==11 else (0 if policy=='return' else 2)]
            orders[me]=[dict(do='move',to=','.join(map(str,dest)))]
    names=list(orders)
    w.rng.shuffle(names)
    start=len(w.log)
    charge=0
    for n in names:
        before=w.uses['moving']
        for a in orders[n]:
            w.act(n,a)
        if n==me:
            charge=w.uses['moving']-before
    if policy in ('return','relocate') and w.day in (11,12):
        assert charge>0 and w.people[me].at==dest
    w.end_day()
    w.audit()
    events=[e for e in w.log[start:] if e['kind']=='gather' and e['what']==E]
    return (sum(e['got'] for e in events if e['by']==me),
            sum(e['got'] for e in events),charge,names,tuple(w.trouble))


def test(seed):
    base=Sandbox(seed,people=8)
    me=next(iter(base.people))
    for _ in range(4):
        step(base,me)
    path=route(observe(deepcopy(base),me))
    if path is None:
        print(seed,'ineligible')
        return
    worlds={k:deepcopy(base) for k in ('continue','wait','return','relocate')}
    a,b=worlds['return'],worlds['relocate']
    days={k:[] for k in worlds}
    for d in range(5,17):
        if d==12:
            assert [(p.at,p.has) for p in a.people.values()]==[(p.at,p.has) for p in b.people.values()]
        for k,w in worlds.items():
            days[k].append(step(w,me,k,path))
        assert all(r[-1][3:]==days['wait'][-1][3:] for r in days.values())
        if d<=12:
            assert days['return'][-1][2]==days['relocate'][-1][2]
        if d==12:
            assert a.sites==b.sites and a.people[me].has==b.people[me].has
    return {k:[sum(row[i] for row in days[k][start:]) for start in (8,0) for i in (0,1)]
            +[w.people[me].has[E]] for k,w in worlds.items()}


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    results={s:test(s) for s in range(55701,55709)}
    for left,right in [('relocate','return'),('return','wait'),('wait','continue')]:
        print(left,'minus',right,'late own/total, full own/total, final own')
        rows=[]
        for seed,arms in results.items():
            if arms:
                delta=[a-b for a,b in zip(arms[left],arms[right])]
                print(seed,*delta)
                rows.append(delta)
        print('means',*[mean(v) for v in zip(*rows)])
