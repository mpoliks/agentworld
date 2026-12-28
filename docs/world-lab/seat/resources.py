"""R2. Synthetic cumulative energy accounts. Raw measurements in hundredths."""
from copy import deepcopy
from pathlib import Path
from statistics import mean
from relocate import Sandbox, E, observe, route, step

CONTRASTS = [('relocate','return'),('wait','continue'),('return','wait')]
FIELDS = 'harvest growth surface spent holdings combined own'.split()


class Meter(Sandbox):
    growth = 0

    def stock(self,key):
        return sum(s[key] for s in self.sites.values() if s['what']==E)

    def end_day(self):
        before=self.stock('left')
        super().end_day()
        self.growth += self.stock('left')-before

    def holdings(self):
        return sum(p.has[E] for p in self.people.values())


def measure(seed):
    base=Meter(seed,people=8)
    me=next(iter(base.people))
    for _ in range(4):
        step(base,me)
    path=route(observe(deepcopy(base),me))
    assert path is not None
    worlds={k:deepcopy(base) for k in ('continue','wait','return','relocate')}
    harvest=dict.fromkeys(worlds,0)
    own=dict.fromkeys(worlds,0)
    for d in range(5,21):
        control=None
        values={}
        for arm,w in worlds.items():
            individual,total,_,order,weather=step(w,me,arm,path)
            if control is None:
                control=order,weather
            assert control==(order,weather) and len(list(w.awake()))==8
            harvest[arm]+=total
            own[arm]+=individual
            g=harvest[arm]
            r=w.growth-base.growth
            s=w.stock('left')-base.stock('left')
            c=w.used[E]-base.used[E]
            h=w.holdings()-base.holdings()
            assert w.stock('deep')==base.stock('deep')
            assert s==r-g and h==g-c and s+h==r-c
            values[arm]=(g,r,s,c,h,s+h,w.people[me].has[E]-base.people[me].has[E],own[arm])
        if d in (12,16,20):
            for a,b in CONTRASTS:
                yield (a,b,d),[x-y for x,y in zip(values[a],values[b])]


def report():
    old={}
    for line in Path(__file__).with_name('R1.txt').read_text().splitlines():
        if ' minus ' in line:
            a,_,b,*_=line.split()
        elif line[:1].isdigit():
            seed,*numbers=map(int,line.split())
            old[a,b,seed]=numbers
    maps={seed:dict(measure(seed)) for seed in range(55701,55709)}
    for a,b in CONTRASTS:
        for d in (12,16,20):
            print(a,'minus',b,d,*FIELDS)
            rows=[]
            for seed,data in maps.items():
                row=data[a,b,d]
                if d==16:
                    start=data[a,b,12]
                    assert [row[7]-start[7],row[0]-start[0],row[7],row[0],row[6]]==old[a,b,seed]
                rows.append(row[:7])
                print(seed,*rows[-1])
            print('means',*[mean(v) for v in zip(*rows)])
            print('positive/tied/negative',*[f"{sum(x>0 for x in v)}/{v.count(0)}/{sum(x<0 for x in v)}" for v in zip(*rows)])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    report()
