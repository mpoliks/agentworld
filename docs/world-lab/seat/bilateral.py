"""R6. One day only. All quantities in hundredths."""
from copy import deepcopy
from stopping import E, Sandbox, GATHER, FULL, step, observe, stop


def terms(a,b):
    low,high=max(1,1-a),b-1
    return (low,high) if low<=high else None


def yield_at(s):
    return min(s,round(FULL*(0.25+0.75*min(1,s/3000))*100/100))


def choose(w):
    names=[p.name for p in w.awake()]
    a=next(iter(w.people))
    at=w.people[a].at
    if a not in names or w.sites.get(at,{}).get('what')!=E:
        return None
    return next(((a,b) for b in names if b!=a and w.people[b].at==at),None)


def settle(base,plans,fee,wait):
    w=deepcopy(base)
    order=list(plans)
    w.rng.shuffle(order)
    start=len(w.log)
    costs={}
    for n in order:
        p=w.people[n]
        left=None
        travel=reads=0
        for act in ([] if n==wait else plans[n]):
            if act['do']=='move':
                before=p.has[E]
                w.act(n,act)
                assert p.at==tuple(map(int,act['to'].split(',')))
                travel=before-p.has[E]
            else:
                assert act['do']=='gather'
                if left is None:
                    w.spend(p,fee,'inspection')
                    reads+=1
                    left=w.sites[p.at]['left']
                if left<=GATHER:
                    break
                expected=yield_at(left)
                w.act(n,act)
                left-=expected
                assert w.sites[p.at]['left']==left
        costs[n]=travel,reads
    w.end_day()
    w.audit()
    assert len(list(w.awake()))==8
    harvest=sum(e['got'] for e in w.log[start:] if e['kind']=='gather')
    surface=sum(s['left'] for s in w.sites.values() if s['what']==E)
    return (order,w.trouble,w.rng.getstate()),{n:p.has[E] for n,p in w.people.items()},costs,harvest,surface


def compare(w,fee):
    pair=choose(w)
    if pair is None:
        return []
    opened=deepcopy(w)
    plans={p.name:stop(observe(opened,p.name)) for p in opened.awake()}
    a,b=pair
    assert plans[a]==plans[b]
    control,held,costs,harvest,surface=settle(opened,plans,fee,None)
    rows=[]
    for waiter,payer in (pair,pair[::-1]):
        shocks,after,_,g,s=settle(opened,plans,fee,waiter)
        assert shocks==control
        x,y=after[waiter]-held[waiter],after[payer]-held[payer]
        total=sum(after.values())-sum(held.values())
        travel,reads=costs[waiter]
        assert x+y<=travel+fee*reads
        rows.append((travel,reads,x,y,x+y,total-x-y,total,g-harvest,s-surface,
                     int(x>0 and y>0),terms(x,y)))
    return rows


def fixtures():
    for a in range(-10,11):
        for b in range(-10,11):
            possible=[t for t in range(1,12) if a+t>0 and b-t>0]
            assert terms(a,b)==((min(possible),max(possible)) if possible else None)
    for s in range(5000):
        assert yield_at(s+1)-yield_at(s) in (0,1)
    w=Sandbox(55001,people=8)
    home=next(k for k,v in w.sites.items() if v['what']==E)
    for p in w.people.values():
        p.at=home
    w.sites[home]['left']=120
    assert all(r[-1] is None and r[0]==0 and r[1]==1 for r in compare(w,1))
    w.sites[home]['left']=0
    assert all(r[0]>0 for r in compare(w,1))
    # Two travelers compete for a small patch. One trip can be avoided.
    home=(3,3)
    w.sites={k:v for k,v in w.sites.items() if v['what']!=E}
    for at,left in [(home,0),((4,3),120),((7,7),4000)]:
        w.sites[at]=dict(what=E,left=left,flow=90,most=5000,deep=0)
    for i,p in enumerate(w.people.values()):
        p.at=home if i<2 else (7,7)
    assert sum(r[-1] is not None for r in compare(w,1))==1
    first=next(iter(w.people.values()))
    first.at=next(k for k,v in w.sites.items() if v['what']!=E)
    assert choose(w) is None


def report():
    print('seed fee waiter travel reads waiterDelta payerDelta joint others total harvest surface zero positiveInterval')
    for seed in range(55801,55809):
        w=Sandbox(seed,people=8)
        me=next(iter(w.people))
        for _ in range(4):
            step(w,me)
        if choose(w) is None:
            print(seed,'ineligible')
            continue
        for fee in (1,0):
            rows=compare(w,fee)
            for role,row in zip('AB',rows):
                print(seed,fee,role,*row)
            print('best',seed,fee,max(r[4] for r in rows),any(r[-1] for r in rows))


if __name__=='__main__':
    import sys
    if not __debug__:
        raise RuntimeError('checks required')
    fixtures()
    if sys.argv[1:]==['--maps']:
        report()
    else:
        print('R6 invented fixtures passed')
