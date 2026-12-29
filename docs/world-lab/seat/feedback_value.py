"""Frozen two-slot continuation calculation. Native units are hundredths."""
from itertools import product
from collections import defaultdict
from fractions import Fraction
from serve import E,Sandbox
from scripts.swarm.native.sandbox import LIVE

HOME,AWAY=(2,3),(4,3)
STATES=list(product((False,True),repeat=2)) # neighbor harvests, neighbor goes first
TAILS=[''.join(t) for t in product('WGM',repeat=2)]

def settle(stocks,state,tail,fee):
    w=Sandbox(59240,people=2,energy=2500)
    a,b=w.people.values()
    a.at=b.at=HOME
    w.sites={at:dict(what=E,left=n,most=5000,deep=0,flow=0)
             for at,n in zip((HOME,AWAY),stocks,strict=True)}
    def act(p,x):
        dest=AWAY if p.at==HOME else HOME
        cmd=dict(do='move',to=f'{dest[0]},{dest[1]}') if x=='M' else dict(do='gather')
        if x=='W': return 'Waited.'
        r=w.act(p.name,cmd)
        assert not r.startswith('Not done')
        return r
    harvest,priority=state
    for p in ([b,a] if priority else [a,b]):
        if p is a: result=act(a,'G')
        else: act(b,'G' if harvest else 'W')
    if fee: w.spend(a,fee,'feedback')
    seen=(result,a.has[E],a.works,a.at)
    for x in tail: act(a,x)
    w.end_day()
    w.audit()
    left=tuple(w.sites[at]['left'] for at in (HOME,AWAY))
    assert sum(left)+a.has[E]+b.has[E]+sum(w.uses.values())==sum(stocks)+5000
    assert b.has[E]>=2500-LIVE-20
    return seen,(a.has[E],*left)

def evaluate(stocks,fee):
    cells={}
    observations={}
    for s,t in product(STATES,TAILS):
        obs,cells[s,t]=settle(stocks,s,t,fee)
        assert observations.setdefault(s,obs)==obs
    def solve(key):
        groups=defaultdict(list)
        for s in STATES: groups[key(s)].append(s)
        choices={}
        totals=[0]*3
        ties=[]
        for label,group in groups.items():
            value={t:sum(cells[s,t][0] for s in group) for t in TAILS}
            best=[t for t in TAILS if value[t]==max(value.values())]
            choices[label]=best[0]
            ties.append((len(group),best))
        for s in STATES:
            totals=[x+y for x,y in zip(totals,cells[s,choices[key(s)]],strict=True)]
        return tuple(Fraction(x,len(STATES)) for x in totals),ties
    return solve(lambda s:None),solve(observations.get),solve(lambda s:s)

def main():
    for stocks in ((180,80),(4500,4500),(0,0)):
        blind,own,perfect=evaluate(stocks,0)
        charged=evaluate(stocks,20)[1]
        assert charged[0]==(own[0][0]-20,*own[0][1:])
        assert charged[1]==own[1]
        gain=own[0][0]-blind[0][0]
        gap=perfect[0][0]-own[0][0]
        assert min(gain,gap)>=0
        print(stocks,'gain',gain,'gap',gap,'net',gain-20)
        for result in (blind,own,perfect): print(*result)
if __name__=='__main__': main()
