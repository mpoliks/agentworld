"""Fresh separate two-day openings. A report, settlement, and outside options."""
from serve import E,Sandbox
from scout_optimum import solve


def trial(east,report,pay,active,seller_first,second):
    w=Sandbox(58131,people=2)
    a,b=w.people.values()
    a.at,b.at=(1,1),(3,1)
    w.sites={at:dict(what=E,left=n,most=5000,deep=0,flow=0)
             for at,n in [((1,1),2000),((7,1),4500*east),((1,7),4500*(not east))]}
    dest='7,1' if 'energy at 7,1 (45.00 there)' in w.view(b.name) else '1,7'
    assert 'energy at 7,1' not in w.view(a.name)
    g=dict(do='gather')
    def execute(person,acts):
        assert len(acts)<=3
        for act in acts:
            result=w.act(person.name,act)
            if result.startswith('Not done'):
                assert act['do']=='give' and seller_first and active
    def buyer():
        execute(a,([dict(do='give',to=b.name,what=E,units=.25)]+[g]*2) if pay
                else ([g]*3 if report else [g,g,dict(do='move',to='7,1')]))
    def seller():
        acts=[dict(do='say',to=a.name,text=dest)] if report else []
        if active:
            acts+=[dict(do='move',to=dest)]+[g]*(2-int(report))
        execute(b,acts)
    for f in ((seller,buyer) if seller_first else (buyer,seller)): f()
    w.end_day()
    view=w.view(a.name)
    if report:
        assert ': '+dest in view
        target='7,1' if ': 7,1' in view else '1,7'
        plan=[dict(do='move',to=target),g,g]
    elif 'energy at 7,1 (0.00 there)' in view:
        plan=[dict(do='move',to='1,7'),g,g]
    else: plan=[g]*3
    if active and second: execute(b,[g]*3)
    execute(a,plan)
    if active and not second: execute(b,[g]*3)
    w.end_day()
    w.audit()
    return a.has[E],b.has[E],sum(e['units'] for e in w.log if e['kind']=='give')


def check():
    alone,informed,value,_=solve(2000)
    from itertools import product
    for active in (False,True):
        rows=[]
        for east,first,second in product((False,True),repeat=3):
            base,free,paid=[trial(east,r,p,active,first,second)
                            for r,p in [(False,False),(True,False),(True,True)]]
            delivered=0 if active and first else 25
            assert paid[2]==delivered and free[0]-paid[0]==173+delivered
            assert paid[1]-free[1]==delivered
            rows.append((free[0]-base[0],base[1]-free[1],delivered))
        sums=tuple(map(sum,zip(*rows)))
        print('active',active,'mean buyer gain, seller loss, payment',[x/8 for x in sums])
        if active:
            assert sums[1]>sums[0]
        else:
            assert sums==(8*value,8,200)
    for n in (1,3,4,5):
        print('reports',n,'buyer maximum',n*value-173,'idle minimum',n)
    assert 4*value-173-25==30 and 25-4==21
    assert 3*(value-1)<173<4*(value-1)

if __name__=='__main__': check()
