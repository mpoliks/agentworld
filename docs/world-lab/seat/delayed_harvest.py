"""S10. Only the displayed note on morning 2 is masked."""
from copy import deepcopy
from types import SimpleNamespace
from serve import E, Sandbox, Session
from forks import check_opening, state
from memory_screen import mask


def compare(ask, start=56001):
    rows = []
    for seed in range(start,start+4):
        base = Session.__new__(Session)
        base.w = Sandbox(seed, people=8)
        base.name = n = next(iter(base.w.people))
        base.frames = []
        base.open_day([])
        note = 'I am '+n
        base.advance(1,[dict(do='remember',text=note),dict(do='wait'),dict(do='wait')])
        base.w.audit()
        if len(base.views)!=8 or base.w.people[n].memory!=note:
            raise ValueError('opening mismatch')
        opening = state(SimpleNamespace(game=base))
        games = {k:deepcopy(base) for k in 'VE'}
        for day in range(2,6):
            for arm in ('VE' if (seed-start+day)%2==0 else 'EV'):
                g = games[arm]
                if day==2:
                    check_opening(g,opening,tuple(base.views))
                if g.w.day!=day or len(g.views)!=8:
                    raise ValueError('inactive roster or stale day')
                view = g.views[n]['view']
                text = mask(view,note) if arm=='E' and day==2 else view
                acts = ask(f'{seed}-{day}-{arm}', text)
                order = list(g.views)
                deepcopy(g.w.rng).shuffle(order)
                pos = len(g.w.log)
                g.advance(day,acts)
                g.w.audit()
                if len(g.views)!=8:
                    raise ValueError('inactive roster')
                events = g.w.log[pos:]
                rows.append(dict(seed=seed,day=day,arm=arm,orders=[a['do'] for a in acts],
                    order=order,weather=deepcopy(g.w.trouble),
                    harvest=sum(e['got'] for e in events if e.get('by')==n
                                and e['kind']=='gather' and e['what']==E),
                    balance=g.w.people[n].has[E]))
    return rows


if __name__ == '__main__':
    seen = {}
    def control(label, text):
        seed,day,arm = label.split('-')
        key = (seed,day)
        assert ('YOUR MEMORY (0 characters)' in text)==(day=='2' and arm=='E')
        if key in seen and day!='2':
            assert seen[key]==text
        seen[key] = text
        return [dict(do='remember',text='blue'),dict(do='wait'),dict(do='wait')]
    rows = compare(control,55990)
    assert len(rows)==32 and len(seen)==16
    for a,b in zip(rows[::2],rows[1::2]):
        assert a['arm']!=b['arm'] and dict(a,arm=b['arm'])==b
    for i in range(4):
        g = Session.__new__(Session)
        g.w = Sandbox(55990+i, people=8)
        g.frames = []
        g.name = next(iter(g.w.people))
        g.open_day([])
        for d in range(1,6):
            if d>=3:
                assert g.views[g.name]['view']==seen[str(55990+i),str(d)]
            note = 'I am '+g.name if d==1 else 'blue'
            g.advance(d,[dict(do='remember',text=note),dict(do='wait'),dict(do='wait')])
            g.w.audit()
    print('Single-day mask, restored views, paired paths and direct native parity passed')
