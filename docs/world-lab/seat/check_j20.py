"""One fixed synthetic fixture. No participant decisions."""
from copy import deepcopy
from html import escape
from integrated import Desk, routes, E
from check_j17 import resolve
from check_j19 import switch
from forks import state
from journal import must_fail

if __name__=='__main__':
    assert not routes(dict(sites=[]))
    assert not routes(dict(sites=[dict(what=E,left=0),dict(what='ore',left=4)]))
    for inherited in (False,True):
        d=Desk()
        d.start(inherited)
        keys=list(d.day.routes)
        assert keys
        for key in keys:
            d.start(inherited)
            g=d.day.game
            view=g.views[g.name]
            label,acts=d.day.routes[key]
            site=next(s for s in view['sites'] if 'site-%s-%s'%s['at']==key and s['what']==E and s['left']>0)
            assert len(acts)==3
            if site['at']==view['at']:
                assert acts==[dict(do='gather')]*3
            else:
                assert acts==[dict(do='move',to='%s,%s'%site['at']),dict(do='gather'),dict(do='gather')]
            ref=deepcopy(g)
            ref.advance(g.w.day,acts)
            d.choose(d.token,key)
            assert label in d.render().decode() and not d.day.mock.received
            d.choose(d.token,'approve')
            d.choose(d.token,'resolve')
            assert d.stage=='settled' and d.history
            assert d.comparison=={n:p.has[E] for n,p in ref.w.people.items()}
            assert d.day.mock.received==[d.ticket.body]
            results=d.day.game.frames[-1]['feedback']
            assert len(results)==3 and all(escape(r) in d.render().decode() for r in results)
        print(len(keys),'routes verified')
    d=Desk('timeout')
    old=d.token
    switch(d)
    must_fail(lambda:d.choose(old,keys[0]))
    must_fail(lambda:d.choose(d.token,'site-999-999'))
    before=state(d.day)
    resolve(d,keys[0])
    assert state(d.day)==before and d.stage=='stopped'
