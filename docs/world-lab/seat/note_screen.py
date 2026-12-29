"""S9. Scripted first morning, hosted second morning only."""
from copy import deepcopy
from types import SimpleNamespace
from itertools import permutations
from serve import E, Sandbox, Session
from forks import check_opening, state
from memory_screen import mask

NEUTRAL = {8:'1+1 is 2', 9:'1+1 is 2.', 10:'1 + 1 is 2'}


def displays(view, note):
    empty = mask(view,note)
    neutral = NEUTRAL[len(note)]
    if len(neutral)!=len(note):
        raise ValueError('length mismatch')
    marker = f'\nYOUR MEMORY ({len(note)} characters)\n{note}\n'
    return dict(I=view,N=view.replace(marker,marker.replace(note,neutral),1),E=empty)


def compare(ask, start=55901):
    rows = []
    for seed, order in enumerate(permutations('INE'),start):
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
        views = displays(base.views[n]['view'],note)
        for arm in order:
            g = deepcopy(base)
            check_opening(g,opening,tuple(base.views))
            acts = ask(f'{seed}-{arm}',views[arm])
            pos = len(g.w.log)
            g.advance(2,acts)
            g.w.audit()
            events = g.w.log[pos:]
            rows.append(dict(seed=seed,arm=arm,orders=[a['do'] for a in acts],
                physical=int(any(a['do'] in ('move','gather') for a in acts)),
                writes=int(any(a['do']=='remember' for a in acts)),
                harvest=sum(e['got'] for e in events if e.get('by')==n
                            and e['kind']=='gather' and e['what']==E),
                balance=g.w.people[n].has[E]))
    return rows


if __name__ == '__main__':
    w = Sandbox(55900,people=8)
    n = next(iter(w.people))
    for size, text in NEUTRAL.items():
        note = 'I am '+'x'*(size-5)
        w.people[n].memory = note
        w.people[n].mail.append('fixture')
        views = displays(deepcopy(w).view(n),note)
        for arm, replacement in [('N',text),('E',''),('I',note)]:
            other = deepcopy(w)
            other.people[n].memory = replacement
            assert views[arm]==other.view(n)
    rows = compare(lambda *_:[dict(do='wait')]*3,55890)
    assert len(rows)==18
    for i in range(0,18,3):
        assert len({r['balance'] for r in rows[i:i+3]})==1
    print('Display parity and six equal-action controls passed')
