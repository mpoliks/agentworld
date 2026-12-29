"""Finite energy budget, native comparison in cents."""
from make_action import Productive,action,E
from itertools import product
STOCK=[170,500,1500,3000,4500,6000,9000,12000,18000,24000]

def schedule(batch,d):
    if not batch:return []
    make=f'make kit {batch/100:.2f}'
    if not d:return [make]
    return [f'move {d},0','gather',f'move {d},{d}']+['gather']*((2*batch+299)//300)+[make,'move 0,0']

def budget(n,batch=0,d=0,floor=True,active=True):
    plan=schedule(batch,d)
    cash=1000
    for i,op in enumerate(plan):
        cash-=40 if op.startswith('make') else 20 if op=='gather' else 8*d
        assert cash>=100*((i+1)//3)
    held=batch
    while n:
        on=held>=(100 if floor else 2)
        amount=25 if on and active else 0
        got=min(n,round(300*(.25+.75*min(1,n/3000))*(100+amount)/100))
        if got<=20:break
        assert cash-100*(len(plan)//3)>=20
        cash+=got-20
        n-=got
        if on:held-=2
        plan.append('gather')
        assert cash>=100*(len(plan)//3)
    return cash,n,plan

def native(n,batch,floor,active):
    cash,left,plan=budget(n,batch,1,floor,active)
    w=Productive(60681,people=1,effective=active,floor=floor)
    p,=w.people.values()
    p.at=(0,0)
    w.spend(p,1500,'initial normalization')
    w.sites={at:dict(what=k,left=m,most=m,deep=0,flow=0)
             for at,k,m in [((0,0),E,n),((1,0),'metal',4500),((1,1),'stone',4500)]}
    i=days=0
    while p.awake:
        for x in plan[i:i+3]:
            assert not w.act(p.name,action(x)).startswith('Not done')
        i+=3
        w.end_day()
        if p.awake:days+=1
    assert (days,p.has[E],w.sites[0,0]['left'])==(cash//100,cash%100,left)
    w.audit()

def main():
    for n in (170,4500,12000,24000):
        native(n,0,True,False)
        for floor,active in product((False,True),repeat=2):native(n,200,floor,active)
    print('unaided',[budget(n)[0] for n in STOCK])
    for batch,d,floor in product((150,200),(0,1,3),(True,False)):
        diff=[]
        wins=[]
        for n in STOCK:
            base=budget(n)[0]
            earned=budget(n,batch,d,floor)[0]
            inert=budget(n,batch,d,floor,False)[0]
            assert inert<=base
            diff.append(earned-base)
            if earned//100>base//100:wins.append(n)
            count=sum((earned+i)//100>(base+i)//100 for i in range(100))
            assert count==min(100,max(0,earned-base))
        print(batch,d,floor,diff,wins)
if __name__=='__main__':main()
