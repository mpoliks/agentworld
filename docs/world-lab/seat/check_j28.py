"""One map plus a displaced sender fixture. No live participation."""
from copy import deepcopy
from types import SimpleNamespace
from participant import Participant, recipients
from serve import Session, collect, E
from check_j17 import resolve
from check_j23 import choose
from check_j26 import clean
from journal import must_fail
from forks import state


def opening(inherited):
    g=Session()
    if inherited:
        for i in range(1,5):
            g.advance(i,collect(g.views[g.name]))
    return g


if __name__=='__main__':
    for inh in (False,True):
        d=Participant(two_days=True)
        d.start(inh)
        targets=d.day.targets
        assert set(targets.values())==({'Wick','Mond'} if inh else {'Wick','Cavo','Zeld'})
        assert not recipients(dict(d.day.game.frames[-1],energy=.99))
        for key,name in targets.items():
            d.start(inh)
            before=state(d.day)
            must_fail(lambda:choose(d,'give-999'))
            choose(d,key)
            assert 'No agreement' in d.render().decode()
            choose(d,'approve')
            stale=d.token
            choose(d,'revoke')
            must_fail(lambda:d.choose(stale,'resolve'))
            assert state(d.day)==before
            choose(d,'change')
            resolve(d,key)
            clean(d.render().decode())
            wait=opening(inh)
            wait.advance(wait.w.day,[])
            ref=opening(inh)
            ref.advance(ref.w.day,[dict(do='give',what=E,to=name,units=1)])
            ref.w.audit()
            assert state(d.day)==state(SimpleNamespace(game=ref))
            events=[e for e in ref.w.log if e['kind']=='give']
            assert len(events)==1 and events[0]['to']==name and events[0]['units']==100
            for n,p in ref.w.people.items():
                assert p.has[E]-wait.w.people[n].has[E]=={ref.name:-100,name:100}.get(n,0)
            assert 'gave you' in ref.views[name]['view'] and 'You gave' in ref.frames[-1]['feedback'][0]
            choose(d,'next')
            resolve(d,'wait')
            ref.advance(ref.w.day,[])
            assert state(d.day)==state(SimpleNamespace(game=ref))
        print(len(targets),'transfer targets passed')
    d=Participant()
    g=d.day.game
    g.w.people[g.name].at=(0,0)
    g.open_day([])
    d.prepare()
    wait=deepcopy(g)
    wait.advance(1,[])
    key,=[k for k,v in d.day.targets.items() if v=='Wick']
    resolve(d,key)
    w=d.day.game.w
    assert w.people['Wick'].at==(4,0)
    assert 'tiles away' in d.day.game.frames[-1]['feedback'][0]
    assert not any(e['kind']=='give' for e in w.log)
    assert all(p.has[E]==wait.w.people[n].has[E] for n,p in w.people.items())
    print('Moving recipient out of reach passed')
