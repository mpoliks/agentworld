"""OPEN1 local, counterfactual energy opportunities. All amounts in hundredths."""
from copy import deepcopy
import json

from serve import E, SEE, Sandbox, dist
from scripts.swarm.native.sandbox import LIVE, PAGE, PAGE_COST, GATHER


def _options(w, name):
    origin = w.people[name].at
    for at, site in sorted(w.sites.items()):
        if site['what'] != E or dist(origin, at) > SEE:
            continue
        sim = deepcopy(w)
        p = sim.people[name]
        moved = at != origin
        if moved:
            sim.act(name, dict(do='move', to=f'{at[0]},{at[1]}'))
            if p.at != at:
                continue
        for n in range(1, 4-int(moved)):
            if not p.works or p.has[E] < GATHER:
                break
            sim.act(name, dict(do='gather'))
            assert sim.log[-1]['kind'] == 'gather'
            gross = site['left'] - sim.sites[at]['left']
            cost = gross + w.people[name].has[E] - p.has[E]
            # Native cost can wear tools. Do not contaminate a longer prefix.
            copy = deepcopy(p)
            pages = (len(copy.memory)+PAGE-1)//PAGE
            upkeep = sim.cost(copy, 'live', LIVE)
            if pages:
                upkeep += sim.cost(copy, 'remember', PAGE_COST*pages)
            net = gross-cost-upkeep
            yield dict(at=list(at), move=moved, gathers=n, gross=gross, cost=cost,
                       upkeep=upkeep, net=net, covers=net >= 0)


def _matching(seats, strict):
    """Maximum number of different sites, one per seat, with a witness."""
    owner = {}

    def visit(name, seen):
        for opt in seats[name]['options']:
            at = tuple(opt['at'])
            if at in seen or opt['net'] < int(strict):
                continue
            seen.add(at)
            if at not in owner or visit(owner[at], seen):
                owner[at] = name
                return True
        return False

    for name in seats:
        visit(name, set())
    return {name: list(at) for at, name in owner.items()}


def census(w):
    """Self-financing options, before competition. Sleeping and lost seats count as uncovered."""
    if w.programs or w.designs:
        raise ValueError('OPEN1 requires no programs or tools')
    seats = {}
    for name, p in w.people.items():
        awake = bool(p.awake and not p.gone)
        options = list(_options(w, name)) if awake else []
        seats[name] = dict(awake=awake, energy=p.has[E], options=options,
                           can_cover=any(o['covers'] for o in options))
    match = _matching(seats, False)
    profitable = _matching(seats, True)
    return dict(day=w.day, seats=seats, distinct_count=len(match), matching=match,
                all_distinct=bool(seats) and len(match)==len(seats),
                profitable_matching=profitable,
                all_profitable=bool(seats) and len(profitable)==len(seats))


def offline():
    import pickle
    w = Sandbox(57091, people=3)
    for p in w.people.values():
        p.at = (0, 0)
        p.mail.append('unread')
        p.news.append('untouched')
    w.sites = {at: dict(what=E, left=3000, most=5000, flow=90, deep=0)
               for at in [(0, 0), (5, 5)]}
    before = pickle.dumps(w)
    r = census(w)
    assert pickle.dumps(w) == before and json.loads(json.dumps(r)) == r
    assert r['distinct_count'] == 1 and not r['all_distinct']
    assert all(x['can_cover'] and len(x['options']) == 3 for x in r['seats'].values())
    for at in [(1, 0), (0, 1)]:
        w.sites[at] = dict(w.sites[0, 0])
    p, q, z = w.people.values()
    p.memory = 'a' * (PAGE+1)
    r = census(w)
    assert r['all_profitable'] and r['all_distinct']
    assert len({tuple(at) for at in r['matching'].values()}) == 3
    for opt in r['seats'][p.name]['options']:
        sim = deepcopy(w)
        if opt['move']:
            assert opt['gathers'] <= 2
            sim.act(p.name, dict(do='move', to=','.join(map(str, opt['at']))))
        for _ in range(opt['gathers']):
            sim.act(p.name, dict(do='gather'))
        sim.end_day()
        assert sim.people[p.name].has[E] == p.has[E]+opt['net']
    w.spend(q, q.has[E]-GATHER+1, 'fixture')
    z.awake = False
    r = census(w)
    assert not r['seats'][q.name]['options'] and not r['seats'][z.name]['options']
    assert r['distinct_count'] == 1 and not r['all_profitable']
    w.sites = {(0, 0): dict(w.sites[0, 0], left=120)}
    p.memory = ''
    # At 120 the second gather drains the site below break-even. At 140 it covers exactly.
    r = census(w)
    assert not r['seats'][p.name]['can_cover']
    w.sites[0, 0]['left'] = 140
    r = census(w)
    assert r['distinct_count'] == 1 and not r['profitable_matching']
    print('Opportunity controls passed')


if __name__ == '__main__':
    offline()
