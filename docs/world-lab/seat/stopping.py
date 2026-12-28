"""R3. No new model decisions. Energy in hundredths."""
from copy import deepcopy
from pathlib import Path
from statistics import mean
from relocate import Sandbox, step, observe, collect, E
from scripts.swarm.native.sandbox import FULL, GATHER

POLICIES = ('original','first','all')


def stop(o):
    plan=collect(o)
    at=o['at']
    stocks={s['at']:round(100*s['left']) for s in o['sites'] if s['what']==E}
    for i,act in enumerate(plan):
        if act['do']=='move':
            at=tuple(map(int,act['to'].split(',')))
        else:
            assert act['do']=='gather'
            left=stocks[at]
            gain=min(left,round(FULL*(0.25+0.75*min(1,left/3000))*100/100))
            if gain<=GATHER:
                return plan[:i]
            stocks[at]-=gain
    return plan


def run(seed):
    base=Sandbox(seed,people=8)
    me=next(iter(base.people))
    for _ in range(4):
        step(base,me)
    arms={(p,wait):deepcopy(base) for p in POLICIES for wait in (False,True)}
    zero=dict.fromkeys(arms,0)
    out={}
    for d in range(5,21):
        control=None
        values={}
        for key,w in arms.items():
            p,wait=key
            views={a.name:observe(w,a.name) for a in w.awake()}
            assert len(views)==8
            plans={n:(stop(o) if p=='all' or (p=='first' and n==me) else collect(o))
                   for n,o in views.items()}
            if wait and d<=12:
                plans[me]=[]
            names=list(plans)
            w.rng.shuffle(names)
            offset=len(w.log)
            for n in names:
                for act in plans[n]:
                    w.act(n,act)
            w.end_day()
            w.audit()
            if control is None:
                control=(names,tuple(w.trouble))
            assert control==(names,tuple(w.trouble)) and len(list(w.awake()))==8
            zero[key]+=sum(e['kind']=='gather' and e['got']==0 for e in w.log[offset:])
            values[key]=(w.made[E]-base.made[E],w.used[E]-base.used[E],
                         sum(a.has[E] for a in w.people.values()),w.people[me].has[E],zero[key])
        if d in (12,16,20):
            def delta(a,b):
                return [x-y for x,y in zip(values[a],values[b])]
            for p in POLICIES:
                out[d,p]=delta((p,True),(p,False))
                if p!='original':
                    out[d,p+'-adopt']=delta((p,False),('original',False))
    return out


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    sample={'sites':[{'at':(0,0),'what':E,'left':0.21}], 'at':(0,0),'size':8}
    assert len(stop(sample))==1 and len(collect(sample))==3
    r2={}
    for line in Path(__file__).with_name('R2.txt').read_text().splitlines():
        if ' minus ' in line:
            active=line.startswith('wait minus continue')
            day=int(line.split()[3])
        elif active and line[:1].isdigit():
            seed,g,_,_,c,h,_,own=map(int,line.split())
            r2[seed,day]=[g,c,h,own]
    maps={s:run(s) for s in range(55701,55709)}
    for d,p in maps[55701]:
        rows=[]
        print(d,p,'harvest spent held own zero')
        for s,m in maps.items():
            row=m[d,p]
            assert row[0]-row[1]==row[2]
            if p=='original':
                assert row[:4]==r2[s,d]
            print(s,*row)
            rows.append(row)
        print('means',*[mean(v) for v in zip(*rows)])
        print('positive/tied/negative',*[f"{sum(x>0 for x in v)}/{v.count(0)}/{sum(x<0 for x in v)}" for v in zip(*rows)])
        print('conflict',sum(v[2]>0 and v[3]<0 for v in rows))
