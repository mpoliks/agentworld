from copy import deepcopy
from unittest.mock import patch
from amount_week import AmountWeek
from check_j41 import check, choose, snapshot, decode, must_fail, Sandbox
from serve import E

for inh in (False,True):
    d=AmountWeek(two_days=True)
    if inh:
        choose(d,'switch')
    assert not d.day.targets and b'Choose amount' in d.render()
    for bad in ('0','01','101','-1','1.0','true','1e1',''):
        must_fail(lambda:choose(d,'amount-'+bad))
    count=0
    for i in range(1,101):
        old=d.token
        choose(d,f'amount-{i}')
        for b in snapshot(d)[1]:
            if b.key not in d.day.targets:
                continue
            count+=1
            assert decode(d,b)==[dict(do='give',to=d.day.targets[b.key],what=E,units=i/100)]
            must_fail(lambda:d.choose(old,b.key))
            if i in (1,29,100):
                check(deepcopy(d),b)
    q=deepcopy(d)
    name=next(iter(q.day.targets.values()))
    q.day.game.w.people[name].has[E]+=12345
    assert q.render()==d.render()
    key=next(iter(d.day.targets))
    choose(d,key)
    stale=d.token
    choose(d,'change')
    choose(d,'amount-29')
    choose(d,key)
    assert b'0.29 energy' in d.render()
    must_fail(lambda:d.choose(stale,'approve'))
    choose(d,'approve')
    must_fail(lambda:choose(d,'amount-1'))
    q=deepcopy(d)
    q.day.cents=30
    must_fail(lambda:choose(q,'resolve'))
    choose(d,'resolve')
    choose(d,'next')
    assert d.day.cents is None and not d.day.targets
    print(inh,count,'transfer bundles passed')

def small(*args,**kwargs):
    w=Sandbox(*args,**kwargs)
    p=next(iter(w.people.values()))
    w.spend(p,p.has[E]-7,'fixture')
    return w

with patch('serve.Sandbox',small):
    d=AmountWeek(two_days=True)
    must_fail(lambda:choose(d,'amount-8'))
    choose(d,'amount-7')
    assert d.day.targets
    print('limited holdings passed')
