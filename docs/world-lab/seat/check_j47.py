from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
from common_orders import snapshot, decode
from check_j41 import choose, Sandbox, state, must_fail
from split_week import SplitWeek
from serve import E


def pair(d,k1,k2,n,m):
    choose(d,f'amount-{n}')
    choose(d,k1)
    names=[d.day.targets[k] for k in (k1,k2)]
    stale=d.token
    must_fail(lambda:choose(d,f'second-{k1}-1'))
    must_fail(lambda:choose(d,f'second-{k2}-{101-n}'))
    choose(d,f'second-{k2}-{m}')
    must_fail(lambda:d.choose(stale,'approve'))
    acts=[dict(do='give',to=name,what=E,units=v/100) for name,v in zip(names,(n,m))]
    assert d.day.direct_plan()==acts
    html=d.render().decode()
    assert f'Total requested · {(n+m)/100:.2f}' in html
    assert html.index(f'Give {names[0]} {n/100:.2f}')<html.index(f'Give {names[1]} {m/100:.2f}')
    menu=deepcopy(d)
    menu.stage='choose'
    b=next(x for x in snapshot(menu)[1] if x.key=='pair')
    assert b.slots[-1]=='wait' and decode(menu,b)==acts
    for action in ('revoke','decline'):
        q=deepcopy(d)
        if action=='revoke':
            choose(q,'approve')
        old=q.token
        choose(q,action)
        choose(q,'change')
        must_fail(lambda:q.choose(old,'resolve'))
        assert not q.day.pair and 'pair' not in q.options() and not q.records
        choose(q,'wait')
    ref=deepcopy(d.day.game)
    ref.advance(d.ticket,acts)
    ref.w.audit()
    choose(d,'approve')
    choose(d,'resolve')
    assert state(d.day)==state(SimpleNamespace(game=ref))
    return names


if __name__=='__main__':
    for inh in (False,True):
        base=SplitWeek(two_days=True)
        if inh:
            choose(base,'switch')
        keys=list(base._near())[:2]
        for order in (keys,keys[::-1]):
            for n,m in ((1,1),(29,71)):
                d=deepcopy(base)
                names=pair(d,*order,n,m)
                for _ in range(6):
                    choose(d,'next')
                    assert not d.day.pair and d.day.cents is None
                    for action in ('wait','approve','resolve'):
                        choose(d,action)
                html=d.render().decode()
                assert html.count('<summary>Day ')==7
                for name,v in zip(names,(n,m)):
                    assert f'to={name} units={v/100}' in html
        print(inh,'four paired weeks passed')
    def positioned(*args,**kwargs):
        w=Sandbox(*args,**kwargs)
        next(iter(w.people.values())).at=(0,0)
        return w
    with patch('serve.Sandbox',positioned):
        d=SplitWeek(two_days=True)
        keys=d._near()
        wick=next(k for k,v in keys.items() if v=='Wick')
        other=next(k for k in keys if k!=wick)
        for order in ((wick,other),(other,wick)):
            q=deepcopy(d)
            names=pair(q,*order,29,71)
            print(names,q.day.game.frames[-1]['feedback'])
            assert 'tiles away' in q.day.game.frames[-1]['feedback'][names.index('Wick')]
            assert sum('You gave' in s for s in q.day.game.frames[-1]['feedback'])==1
    def limited(*args,**kwargs):
        w=Sandbox(*args,**kwargs)
        p=next(iter(w.people.values()))
        w.spend(p,p.has[E]-7,'fixture')
        return w
    with patch('serve.Sandbox',limited):
        d=SplitWeek(two_days=True)
        a,b=list(d._near())[:2]
        choose(d,'amount-3')
        choose(d,a)
        must_fail(lambda:choose(d,f'second-{b}-5'))
        choose(d,f'second-{b}-4')
        assert b'Total requested' in d.render()
        print('available balance cap passed')
