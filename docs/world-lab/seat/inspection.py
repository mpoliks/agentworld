"""R4. All amounts expressed in hundredths. None means no inspection."""
from copy import deepcopy
from collections import Counter
from pathlib import Path
from statistics import mean
from stopping import Sandbox, step, observe, stop, E, GATHER

FEES=(None,0,1,5)


def turn(w,me,fee,wait,stats):
    plans={p.name:stop(observe(w,p.name)) for p in w.awake()}
    assert len(plans)==8
    if wait and w.day<=12:
        plans[me]=[]
    names=list(plans)
    w.rng.shuffle(names)
    start=len(w.log)
    for name in names:
        p=w.people[name]
        for i,a in enumerate(plans[name]):
            if fee is not None and a['do']=='gather':
                stats['reads']+=1
                w.spend(p,fee,'inspection')
                site=w.sites[p.at]
                assert site['what']==E
                if site['left']<=GATHER:
                    stats['cancelled']+=len(plans[name])-i
                    break
            w.act(name,a)
    w.end_day()
    w.audit()
    assert len(list(w.awake()))==8
    events=[e for e in w.log[start:] if e['kind']=='gather']
    stats['empty']+=sum(e['got']==0 for e in events)
    return (names,tuple(w.trouble)),events


def run(seed):
    base=Sandbox(seed,people=8)
    me=next(iter(base.people))
    for _ in range(4):
        step(base,me)
    arms={(f,p):deepcopy(base) for f in FEES for p in (False,True)}
    stats={k:Counter() for k in arms}
    results={}
    for day in range(5,21):
        control=None
        values={}
        paths={}
        for k,w in arms.items():
            f,p=k
            conditions,events=turn(w,me,f,p,stats[k])
            if control is None:
                control=conditions
            assert control==conditions
            s=stats[k]
            values[k]=(w.made[E]-base.made[E],w.used[E]-base.used[E],
                       sum(a.has[E] for a in w.people.values()),w.people[me].has[E],
                       s['empty'],s['reads'],s['cancelled'])
            paths[k]=events
            if f in (1,5):
                assert paths[k]==paths[0,p]
                assert values[0,p][2]-values[k][2]==f*s['reads']
        if day in (12,16,20):
            def delta(a,b):
                return [x-y for x,y in zip(values[a],values[b])]
            for f in FEES:
                results[day,'pause',f]=delta((f,True),(f,False))
                if f is not None:
                    results[day,'adopt',f]=delta((f,False),(None,False))
    return results


def report():
    ref={}
    active=False
    for line in Path(__file__).with_name('R3.txt').read_text().splitlines():
        if ' harvest ' in line:
            d,label,*_=line.split()
            active=label=='all'
        elif active and line[:1].isdigit():
            seed,*vals=map(int,line.split())
            ref[seed,int(d)]=vals
    maps={seed:run(seed) for seed in range(55701,55709)}
    for d,kind,f in maps[55701]:
        print(d,kind,f,'harvest spent held own empty reads cancelled')
        rows=[]
        for seed,data in maps.items():
            r=data[d,kind,f]
            assert r[0]-r[1]==r[2]
            if f is None:
                assert r[:5]==ref[seed,d]
            print(seed,*r)
            rows.append(r)
        print('means',*[mean(v) for v in zip(*rows)])
        print('positive/tied/negative',*[f"{sum(x>0 for x in v)}/{v.count(0)}/{sum(x<0 for x in v)}" for v in zip(*rows)])
        if kind=='pause':
            print('conflict',sum(v[2]>0 and v[3]<0 for v in rows))
        elif f==0:
            print('fixed-path break-even in hundredths',sum(v[2] for v in rows)/sum(v[5] for v in rows))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    report()
