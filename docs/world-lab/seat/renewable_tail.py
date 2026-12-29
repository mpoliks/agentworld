"""R12. Four scripted branches of one constructed fixture, hundredths."""
from copy import deepcopy
from renewable import fixture,addition,E,dist
from credit_reserves import receipt
from scripts.swarm.native.sandbox import GATHER,LIVE,WORKS


def branch(start,pair,release):
    w=deepcopy(start)
    seats=list(w.people.values())
    nights=[0,0]
    trigger=[None,None]
    potential=[0,0]
    joint=spill=dry=refusals=0
    for t in range(1,616):
        orders=[]
        active=bool(w.awake())
        for i,p in enumerate(seats):
            if not p.awake or p.gone or (i and not pair):
                continue
            if release and t>30 and p.has[E]<=7*LIVE and trigger[i] is None:
                trigger[i]=t
            at=(i if pair else ((t-1)//2)%2,0)
            assert dist(p.at,at)<=1
            plan=[]
            if pair and t==1 and not i:
                plan.append(dict(do='give',to=seats[1].name,what=E,units=1.01))
            if p.at!=at:
                plan.append(dict(do='move',to=f'{at[0]},0'))
            s=w.sites[at]['left']
            for _ in range(WORKS-len(plan)):
                gain=receipt(s)
                if gain<=GATHER or (trigger[i] is None and s-gain<3000):
                    break
                plan.append(dict(do='gather'))
                s-=gain
            orders.append((p.name,plan))
        offset=len(w.log)
        for name,plan in orders:
            for a in plan:
                w.act(name,a)
        before=[v['left'] for v in w.sites.values()]
        w.end_day()
        w.audit()
        refusals+=sum(e['kind']=='refused' for e in w.log[offset:])
        for i,(k,s) in enumerate(w.sites.items()):
            bad=any(dist(k,at)<=r for at,r,_ in w.trouble)
            dry+=int(bad)
            gain=addition(t,bad)
            potential[i]+=gain
            assert s['left']==min(5000,before[i]+gain)
            spill+=before[i]+gain-s['left']
        for i,p in enumerate(seats):
            nights[i]+=int(p.awake and not p.gone)
        joint+=int(len(w.awake())==2)
        stock=[s['left'] for s in w.sites.values()]
        if active:
            last=t,stock,potential.copy(),spill
        gross=w.made[E]-2519
        ground=sum(g.has[E] for g in w.ground.values())
        assert sum(stock)+gross+spill==9000+sum(potential)
        assert sum(p.has[E] for p in seats)+ground+w.used[E]==2519+gross
        assert w.used[E]==sum(nights)*LIVE+w.uses['moving']+w.uses['gathering']
        if t==30:
            assert gross==7200 and sum(stock)==6604 and spill==0
            assert [p.has[E] for p in seats]==([2759,480] if pair else [6108,0])
        yield w.rng.getstate(),tuple(w.trouble)
    assert not w.living()
    end,opening,past,prior=last
    wet=sum(addition(t,False) for t in range(end+1,616))
    tail=sum(max(0,s+x-y-5000) for s,x,y in zip(opening,potential,past))
    bound=sum(max(0,s+wet-5000) for s in opening)
    assert spill==prior+tail and tail<=bound
    print('pair' if pair else 'solo','release' if release else 'hold',
          'trigger',trigger,'nights',nights,'joint',joint,'last',end,
          'gross',gross,'costs move/gather',w.uses['moving'],w.uses['gathering'],
          'spill active/tail/max tail',prior,tail,bound,'terminal',stock,ground,
          'refused',refusals,'dry',dry,'growth',potential)


if __name__=='__main__':
    w=fixture()
    w.regrow=1.
    paths=[branch(w,p,r) for p in (False,True) for r in (False,True)]
    for shocks in zip(*paths,strict=True):
        assert len(set(shocks))==1
