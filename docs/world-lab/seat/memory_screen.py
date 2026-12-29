"""S8. Mask only the cached view. Native view reads consume mail."""
from copy import deepcopy
from types import SimpleNamespace
from serve import E, Sandbox, Session
from forks import check_opening, state


def mask(view, note):
    block = f'\nYOUR MEMORY ({len(note)} characters)\n{note}\n'
    if not note or view.count(block) != 1:
        raise ValueError('memory mismatch')
    return view.replace(block, '\nYOUR MEMORY (0 characters)\n(empty)\n', 1)


def compare(ask, seed=55801):
    base = Session.__new__(Session)
    base.w = Sandbox(seed, people=8)
    base.name = n = next(iter(base.w.people))
    base.frames = []
    base.open_day([])
    rows = []

    def step(g, arm, view):
        actions = ask(f'{seed}-{arm}', view)
        start = len(g.w.log)
        g.advance(g.w.day, actions)
        g.w.audit()
        events = g.w.log[start:]
        rows.append(dict(arm=arm, orders=[a['do'] for a in actions],
                         physical=int(any(a['do'] in ('move','gather') for a in actions)),
                         harvest=sum(e['got'] for e in events if e.get('by')==n
                                     and e['kind']=='gather' and e['what']==E),
                         balance=g.w.people[n].has[E]))

    step(base,'first',base.views[n]['view'])
    note = base.w.people[n].memory
    if n not in base.views or not note:
        return rows
    opening = state(SimpleNamespace(game=base))
    view = base.views[n]['view']
    for arm, text in [('visible',view), ('masked',mask(view,note))]:
        g = deepcopy(base)
        check_opening(g,opening,tuple(base.views))
        step(g,arm,text)
    return rows


if __name__ == '__main__':
    world = Sandbox(55800,people=8)
    name = next(iter(world.people))
    world.people[name].memory = 'blue'
    world.people[name].mail.append('fixture')
    other = deepcopy(world)
    other.people[name].memory = ''
    assert mask(world.view(name),'blue') == other.view(name)
    wait = [{'do':'wait'}]*3
    assert len(compare(lambda *_:wait,55800)) == 1
    def ask(label, view):
        if label.endswith('first'):
            return [dict(do='remember',text='blue')]+wait[:2]
        assert ('blue' in view)==label.endswith('visible')
        return wait
    _,a,b = compare(ask,55800)
    assert dict(a,arm='masked')==b
    print('Mask, ineligibility and equal-order controls passed')
