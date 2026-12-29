"""One fixed synthetic map. No recruited participants."""
from types import SimpleNamespace
from participant import Week
from check_j23 import choose
from check_j17 import resolve
from check_j26 import clean
from journal import must_fail
from forks import state
from serve import Session,collect,E

if __name__=='__main__':
    for inh in (False,True):
        d=Week(two_days=True)
        ref=Session()
        if inh:
            choose(d,'switch')
            for i in range(1,5):
                ref.advance(i,collect(ref.views[ref.name]))
        for i,key in enumerate(('delegate','wait','note','delegate','wait','delegate','wait')):
            assert not d.day.choice and d.day.approved is None and d.ticket==ref.w.day
            must_fail(lambda:choose(d,'resolve'))
            assert state(d.day)==state(SimpleNamespace(game=ref))
            plan={'delegate':collect(ref.views[ref.name]),'wait':[],
                  'note':[dict(do='remember',text='new_direct_note')]}[key]
            ref.advance(ref.w.day,plan)
            resolve(d,key)
            assert state(d.day)==state(SimpleNamespace(game=ref))
            html=d.render().decode()
            clean(html)
            assert len(d.records)==i+1
            if i!=6:
                assert 'Local replay' not in html and 'Hypothetical' not in html
                token=d.token
                choose(d,'next')
                must_fail(lambda:d.choose(token,'next'))
                must_fail(lambda:choose(d,'switch'))
        assert html.count('<summary>Day ')==7 and 'Hypothetical · What would' in html
        assert d.records[-1][0]==(11 if inh else 7)
        assert not d.options() and d.render().decode()==html
        print('Seven decisions matched',inh)
    d=Week(two_days=True)
    w=d.day.game.w
    p=w.people[d.day.game.name]
    w.used[E]+=p.has[E]
    p.has[E]=0
    d.day.game.open_day([])
    d.prepare()
    resolve(d,'wait')
    assert not d.options() and not d.day.game.w.people[p.name].awake
    assert b'no longer awake' in d.render() and not d.hypothetical
    must_fail(lambda:choose(d,'next'))
    print('Early stop passed')
