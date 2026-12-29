"""Local speech only. Two synthetic openings plus an isolated boundary check."""
from copy import deepcopy
from types import SimpleNamespace
from participant import Participant, BROADCAST, SPEECH_COST
from serve import E, Sandbox, observe, collect
from scripts.swarm.native.sandbox import HEAR
from check_j17 import resolve
from check_j23 import choose
from check_j26 import clean
from journal import must_fail
from forks import state


if __name__=='__main__':
    command=dict(do='say',to='all',text='I am here.')
    assert SPEECH_COST==1
    for inh in (False,True):
        d=Participant(two_days=True)
        d.start(inh)
        g=d.day.game
        wait=deepcopy(g)
        wait.advance(wait.w.day,[])
        before=state(d.day)
        choose(d,'speak')
        assert b'say all I am here.' in d.render() and b'0.01 energy' in d.render()
        choose(d,'approve')
        old=d.token
        choose(d,'revoke')
        must_fail(lambda:d.choose(old,'resolve'))
        assert state(d.day)==before
        choose(d,'change')
        resolve(d,'speak')
        assert all(BROADCAST not in v['view'] for v in g.views.values())
        ref=deepcopy(g)
        ref.advance(ref.w.day,[command])
        assert state(d.day)==state(SimpleNamespace(game=ref))
        assert not any(e['kind']=='give' for e in ref.w.log)
        heard=sum(BROADCAST in o['view'] for n,o in ref.views.items() if n!=ref.name)
        assert heard>0 and ref.frames[-1]['feedback']==[f'say · {heard} heard you.']
        for n,p in ref.w.people.items():
            assert wait.w.people[n].has[E]-p.has[E]==(1 if n==ref.name else 0)
            if n!=ref.name:
                assert collect(ref.views[n])==collect(wait.views[n])
        choose(d,'next')
        resolve(d,'wait')
        html=d.render().decode()
        clean(html)
        assert 'I am here.' in html and 'heard you' in html and 'said to all near' not in html
        assert html==d.render().decode()
        print('morning',g.w.day,'deliveries',heard)
    w=Sandbox(55001,people=3)
    p,q,r=w.people.values()
    p.at,q.at,r.at=(0,0),(HEAR,HEAR),(HEAR+1,0)
    cash=p.has[E]
    assert w.act(p.name,command)=='1 heard you.'
    assert BROADCAST in observe(w,q.name)['view'] and BROADCAST not in observe(w,r.name)['view']
    q.at=r.at
    assert 'nobody is near' in w.act(p.name,command)
    assert p.has[E]==cash-SPEECH_COST
    w.audit()
    print('Hearing boundary and no-delivery cost passed')
