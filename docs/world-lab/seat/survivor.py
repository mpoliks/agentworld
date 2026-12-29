"""R13. Two matched synthetic forks on the R12 fixture. Integer hundredths."""
from copy import deepcopy
from renewable import fixture,addition,E,dist
from credit_reserves import receipt
from scripts.swarm.native.sandbox import SEE,GATHER,LIVE,WORKS


class Path:
    def __init__(self,release):
        self.w=fixture()
        self.w.regrow=1.
        self.release=release
        self.open=[False,False]
        self.nights=[0,0]
        self.joint=self.spill=self.refused=self.growth=0

    def sees_sleep(self):
        return any(not q.awake and dist(p.at,q.at)<=SEE
                   for p in self.w.awake() for q in self.w.living())

    def step(self,mobile=False):
        w=self.w
        t=w.day
        seats=list(w.people.values())
        plans=[]
        for i,p in enumerate(seats):
            if p.gone or not p.awake:
                continue
            if self.release and t>30 and p.has[E]<=7*LIVE:
                self.open[i]=True
            target=(((t-1)//2)%2 if mobile else i,0)
            assert dist(p.at,target)<=SEE
            commands=[]
            if p.at!=target:
                commands.append(dict(do='move',to=f'{target[0]},0'))
            if t==1 and i==0:
                commands.append(dict(do='give',to=seats[1].name,what=E,units=1.01))
            stock=w.sites[target]['left']
            while len(commands)<WORKS:
                take=receipt(stock)
                if take<=GATHER or (not self.open[i] and stock-take<3000):
                    break
                commands.append(dict(do='gather'))
                stock-=take
            plans.append((p.name,commands))
        offset=len(w.log)
        for name,commands in plans:
            for a in commands:
                w.act(name,a)
        before={k:s['left'] for k,s in w.sites.items()}
        w.end_day()
        w.audit()
        self.refused+=sum(e['kind']=='refused' for e in w.log[offset:])
        for k,s in w.sites.items():
            raw=addition(t,any(dist(k,x)<=r for x,r,_ in w.trouble))
            assert s['left']==min(5000,before[k]+raw)
            self.growth+=raw
            self.spill+=before[k]+raw-s['left']
        for i,p in enumerate(seats):
            self.nights[i]+=int(p.awake and not p.gone)
        self.joint+=int(len(w.awake())==2)
        self.gross=w.made[E]-2519
        self.left=sum(s['left'] for s in w.sites.values())
        self.ground=sum(g.has[E] for g in w.ground.values())
        assert 9000+self.growth==self.gross+self.left+self.spill
        assert w.used[E]==sum(self.nights)*LIVE+w.uses['moving']+w.uses['gathering']
        assert 2519+self.gross==sum(p.has[E] for p in seats)+self.ground+w.used[E]

    def snapshot(self):
        w=self.w
        return ([(k,v) for k,v in vars(self).items() if k!='w'],
                [(k,v) for k,v in vars(w).items() if k not in ('rng','people')],
                w.rng.getstate(),[(k,vars(v)) for k,v in w.people.items()])


if __name__=='__main__':
    for release in (False,True):
        fixed=Path(release)
        while fixed.w.day<=615 and not fixed.sees_sleep():
            fixed.step()
        assert fixed.sees_sleep()
        travel=deepcopy(fixed)
        assert fixed.snapshot()==travel.snapshot()
        print('release',release,'first visible sleep',fixed.w.day)
        for t in range(fixed.w.day,616):
            fixed.step()
            travel.step(True)
            assert fixed.w.rng.getstate()==travel.w.rng.getstate()
            assert fixed.w.trouble==travel.w.trouble
        assert (fixed.nights,fixed.gross,fixed.spill)==(
            ([119,83],20787,0) if release else ([88,48],12000,5000))
        for p in (fixed,travel):
            assert not p.w.living() and p.growth==18000
            print('nights',p.nights,'joint',p.joint,'harvest',p.gross,'move',p.w.uses['moving'],
                  'gather',p.w.uses['gathering'],'spill',p.spill,'surface',p.left,
                  'ground',p.ground,'refused',p.refused)
