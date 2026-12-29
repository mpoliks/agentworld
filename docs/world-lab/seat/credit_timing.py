"""R8. One constructed fixture, all four execution orders. Integer hundredths."""
from copy import deepcopy
from itertools import product
from serve import Sandbox,E


def fixture():
    w=Sandbox(55001,people=2,energy=0,regrow=0)
    w.sites={}
    for i,p in enumerate(w.people.values()):
        p.at=(i,0)
        w.sites[p.at]=dict(what=E,left=4500,flow=90,most=5000,deep=0)
        w.bring(p,E,(2500,19)[i])
    w.audit()
    return w


def branch(initial,order,arm,advance,repay):
    w=deepcopy(initial)
    a,b=w.people.values()
    skipped=0
    history=[]
    for day,late in enumerate(order):
        plans=[[dict(do='gather') for _ in range(3)] for p in (a,b)]
        if arm=='wait':
            plans[0]=[]
        if arm in ('wait','borrower-waits'):
            plans[1]=[]
        if day==0 and advance:
            plans[0][0]=dict(do='give',what=E,units=advance/100,to=b.name)
        if day==1 and repay:
            plans[1][-1]=dict(do='give',what=E,units=repay/100,to=a.name)
        for i in ((1,0) if late else (0,1)):
            p=(a,b)[i]
            if not p.awake:
                skipped+=len(plans[i])
                continue
            for act in plans[i]:
                w.act(p.name,act)
        w.end_day()
        w.audit()
        history.append((w.rng.getstate(),tuple(w.trouble),a.awake,b.awake))
    stock=tuple(s['left'] for s in w.sites.values())
    gross=sum(e['got'] for e in w.log if e['kind']=='gather')
    assert gross==9000-sum(stock)==w.made[E]-2519
    assert a.has[E]+b.has[E]+sum(stock)+w.used[E]==11519
    assert not a.gone and not b.gone
    given=tuple(e['units'] for e in w.log if e['kind']=='give')
    refused=tuple(e['what'] for e in w.log if e['kind']=='refused')
    assert gross%300==0
    result=(a.has[E],b.has[E],*stock,gross//300,refused,skipped,given,
            tuple((x[2],x[3]) for x in history))
    return result,tuple(x[:2] for x in history),w.log


if __name__=='__main__':
    initial=fixture()
    arms=[('wait',0,0),('borrower-waits',0,0),('self',0,0),('gift',100,0),
          ('default',100,0),*(('return',100,r) for r in (380,381,400,1299,1300)),
          ('gift',101,0),('return',101,400)]
    common=None
    summaries={}
    for order in product((False,True),repeat=2):
        paths={}
        for arm in arms:
            row,weather,log=branch(initial,order,*arm)
            if common is None:
                common=weather
            assert weather==common
            paths[arm]=(row,log)
            key=(order[0],arm)
            assert summaries.setdefault(key,row)==row
        assert paths['gift',100,0]==paths['default',100,0]
        base=paths['self',0,0][0]
        assert base[:2]==paths['borrower-waits',0,0][0][:2]
        for r in (380,381,400,1299,1300):
            row=paths['return',100,r][0]
            if not order[0]:
                assert (row[0]-base[0],row[1]-base[1])==(r-380,1300-r)
                assert row[7]==(100,r)
            else:
                assert row[7]==(100,) and 'give' in row[5]
    print('48 checks passed. Holdings and stock in hundredths.')
    for (late,arm),row in summaries.items():
        print('late' if late else 'early',*arm,*row[:5],len(row[5]),row[6],row[7],row[8])
