"""R11. Integer hundredths, fixed R8 sites. No language-model decisions."""
from copy import deepcopy
from math import sin,pi
from credit_timing import fixture
from serve import E,dist


def addition(t,bad):
    return round(90*(.991**t*(1+.45*sin(2*pi*t/30)))*(.1 if bad else 1))


def bounds():
    cutoff=1
    while 130.5*.991**cutoff>=.5:
        cutoff+=1
    wet=[addition(t,False) for t in range(1,cutoff)]
    safe=next(i for i in range(len(wet)+1) if sum(wet[i:])<=5000-4024)
    print('cutoff, wet potential/site, sufficient nights',cutoff,sum(wet),safe)
    print('threshold solo upper bound on nights',(2500+(3000+2*sum(wet))*14//15)//100)
    assert max(wet)<=131


def path(start,pair,weather):
    w=deepcopy(start)
    a,b=w.people.values()
    active=[a,b] if pair else [a]
    potential=spills=moves=dry=0
    for t in range(1,31):
        if not all(p.awake for p in active):
            break
        plans=[]
        for i,p in enumerate(active):
            target=(i if pair else ((t-1)//2)%2,0)
            assert dist(p.at,target)<=1
            plan=[]
            if pair and t==1 and p is a:
                plan.append(dict(do='give',to=b.name,what=E,units=1.01))
            if p.at!=target:
                plan.append(dict(do='move',to='1,0' if target[0] else '0,0'))
                moves+=1
            count=min(3-len(plan),(w.sites[target]['left']-3000)//300)
            assert count>=0
            plans.append(plan+[dict(do='gather') for _ in range(count)])
        for p,plan in zip(active,plans):
            for act in plan:
                w.act(p.name,act)
        before={k:s['left'] for k,s in w.sites.items()}
        w.end_day()
        w.audit()
        shock=(w.rng.getstate(),tuple(w.trouble))
        assert weather.setdefault(t,shock)==shock
        for k,s in w.sites.items():
            bad=any(dist(k,at)<=r for at,r,_ in w.trouble)
            dry+=int(bad)
            gain=addition(t,bad)
            potential+=gain
            assert s['left']==min(5000,before[k]+gain)
            spills+=before[k]+gain-s['left']
        assert not any(e['kind']=='refused' for e in w.log)
        assert all(e['got']==300 for e in w.log if e['kind']=='gather')
        stock=sum(s['left'] for s in w.sites.values())
        gross=w.made[E]-2519
        ground=sum(g.has[E] for g in w.ground.values())
        assert stock+gross==9000+potential-spills
        assert w.used[E]==100*t*len(active)+8*moves+gross//300*20
        if t in (8,16,30):
            print('pair' if pair else 'solo',t,'growth',potential,'dry',dry,'spill',spills,
                  'gross',gross,'stock',stock,'moves',moves,'held',a.has[E],b.has[E],
                  'ground',ground,'spent',w.used[E])
    return w.day-1


if __name__=='__main__':
    bounds()
    w=fixture()
    w.regrow=1.
    weather={}
    for pair in (False,True):
        print('completed nights',path(w,pair,weather))
