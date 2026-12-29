"""Two-day single collector optimum with passive observer. Units in hundredths."""
from scout_value import trial
from serve import Sandbox,E
from scripts.swarm.native.sandbox import GATHER,STEP,LIVE

def solve(stock):
    w=Sandbox(57845,people=2)
    a,b=w.people.values()
    a.at=(1,1)
    w.sites={a.at:dict(what=E,left=stock,most=5000,deep=0,flow=0)}
    h=[0]
    for i in range(6):
        if i==3: w.end_day()
        w.act(a.name,dict(do='gather'))
        h.append(a.has[E]-2500+(LIVE if i>=3 else 0))
    cost=6*STEP
    rich=300-GATHER
    # Without a day-one move, both blind day-two alternatives are symmetric.
    blind=h[3]+rich-GATHER-cost
    stay=h[6]
    scout=h[2]+2*rich-cost
    depart=[]
    for i in range(3):
        hit=h[i]+(2-i+3)*rich-cost
        miss=h[i]-(2-i)*GATHER+2*rich-2*cost
        depart.append((hit+miss)/2)
    free=h[3]+2*rich-cost
    base=2500-2*LIVE
    assert base+free==trial('report',True,stock)[0]
    assert base+scout==trial('scout',True,stock)[0]
    assert base+depart[2]==sum(trial('late',e,stock)[0] for e in [True,False])/2
    alone=max(stay,blind,scout,*depart)
    return base+alone,base+max(alone,free),max(0,free-alone),depart

if __name__=='__main__':
    for s,target in [(4500,0),(2000,57)]:
        row=solve(s)
        print(s,row)
        assert row[2]==target
