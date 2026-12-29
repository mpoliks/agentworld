"""S7 synthetic openings only. Hosted adapter stays outside the checkout."""
from copy import deepcopy
from types import SimpleNamespace
from serve import E, Sandbox, Session, collect
from forks import state, check_opening


def compare(ask, seed=55701):
    base = Session.__new__(Session)
    base.w = Sandbox(seed, people=8)
    base.name = n = next(iter(base.w.people))
    base.frames = []
    base.open_day([])
    rows = []
    for day in (1, 5):
        while base.w.day < day:
            base.advance(base.w.day, collect(base.views[n]))
            base.w.audit()
        expected = state(SimpleNamespace(game=base))
        view = base.views[n]
        site = base.w.sites.get(view['at'], {})
        for arm in ('collector', 'model'):
            g = deepcopy(base)
            check_opening(g, expected, tuple(base.views))
            acts = collect(view) if arm == 'collector' else ask(f'{seed}-{day}', view['view'])
            start = len(g.w.log)
            g.advance(day, acts)
            g.w.audit()
            events = [e for e in g.w.log[start:] if e.get('by') == n and e['kind']=='gather']
            rows.append(dict(day=day, arm=arm, at=view['at'], end=g.w.people[n].at,
                             stock=site.get('left',0) if site.get('what')==E else 0,
                             attempts=sum(a['do']=='gather' for a in acts),
                             successes=sum(e['got']>0 for e in events),
                             harvest=sum(e['got'] for e in events if e['what']==E),
                             balance=g.w.people[n].has[E]))
    return rows


if __name__ == '__main__':
    rows = compare(lambda *_: [{'do':'wait'}]*3, 55700)
    assert rows == compare(lambda *_: [{'do':'wait'}]*3, 55700)
    for a,b in zip(rows[::2], rows[1::2]):
        assert a['at']==b['at']==b['end'] and b['attempts']==b['harvest']==0
    print('Opening fixture passed')
