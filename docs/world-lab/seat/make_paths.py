"""MAKE1. Isolated physical routes. No hosted decisions. Units are hundredths."""
from collections import Counter
from copy import deepcopy
from make_action import Productive, action
from scripts.swarm.native.sandbox import E, GATHER, dist

SEED = 56491
SITES = {E: (3, 3), 'metal': (4, 3), 'stone': (4, 4)}
ROUTES = ('unaided', 'kit', 'zero')
START = 5000
OPEN = 2500


def orders(route, day):
    if route != 'unaided':
        if day == 1:
            return ['move 4,3', 'gather', 'move 4,4']
        if day == 2:
            return ['gather', 'gather', 'make kit 2']
        if day == 3:
            return ['move 3,3', 'gather', 'gather']
    return ['gather'] * 3


def stocks(w):
    return {k: w.sites[at]['left'] for k, at in SITES.items()}


def replenishment(w):
    # Native drought is drawn during end_day. Use that realized weather
    # with the previous day's season and fade, before clipping to capacity.
    earlier = stocks(w)
    fade = (1-w.dearer)**w.day * w.season()
    w.end_day()
    w.audit()
    actual, potential = {}, {}
    for k, at in SITES.items():
        bad = any(dist(at, t) <= r for t, r, _ in w.trouble)
        s = w.sites[at]
        potential[k] = round(s['flow'] * w.regrow * (fade if k == E else 1)
                             * (0.1 if bad else 1))
        actual[k] = s['left'] - earlier[k]
        assert actual[k] == min(potential[k], START-earlier[k])
    return actual, potential


def path(route, regrow, floor, skip=False):
    if route not in ROUTES or regrow not in (0, 1, 100) or (skip and regrow):
        raise ValueError('unregistered path')
    w = Productive(SEED, people=1, effective=(route != 'zero'), floor=floor)
    p, = w.people.values()
    p.at = SITES[E]
    assert p.has[E] == OPEN
    w.regrow = regrow
    w.sites = {at: dict(what=k, left=START, most=START, deep=0, flow=500)
               for k, at in SITES.items()}
    harvested, growth, available = Counter(), Counter(), Counter()
    costs = Counter(moving=0, gathering=0, making=0, upkeep=0)
    days = []
    empty = skipped = 0
    for day in range(1, 13):
        assert w.day == day and p.awake and not p.gone and not w.programs
        slots = []
        for i, command in enumerate(orders(route, day), 1):
            before, kit = p.has[E], p.has['kit']
            resource, gross = None, 0
            if skip and command == 'gather' and p.at == SITES[E] and stocks(w)[E] <= GATHER:
                command = 'wait'
                skipped += 1
            if command != 'wait':
                act = action(command)
                pos = len(w.log)
                w.act(p.name, act)
                event = w.log[-1]
                assert len(w.log) > pos and event['kind'] == act['do'], (command, event)
                if act['do'] == 'gather':
                    resource, gross = event['what'], event['got']
                    harvested[resource] += gross
                    empty += int(gross == 0)
                cost = before - p.has[E] + (gross if resource == E else 0)
                costs[{'gather':'gathering', 'make':'making', 'move':'moving'}[act['do']]] += cost
            else:
                cost = 0
            slots.append(dict(slot=i, command=command, cost=cost, resource=resource, gross=gross,
                              energy=p.has[E], kit=p.has['kit'], kit_change=p.has['kit']-kit))
        pre = p.has[E]
        actual, potential = replenishment(w)
        costs['upkeep'] += pre-p.has[E]
        growth.update(actual)
        available.update(potential)
        stock = stocks(w)
        assert p.awake and not p.gone and not w.programs
        assert p.has[E] == OPEN + harvested[E] - sum(costs.values())
        assert sum(costs.values()) == w.used[E]
        for k in SITES:
            assert stock[k] == START + growth[k] - harvested[k]
        if regrow == 100:
            assert all(x == START for x in stock.values())
        made = p.has['kit'] + w.used['kit']
        assert made == (200 if day >= 2 and route != 'unaided' else 0)
        assert p.has['metal'] + made == harvested['metal']
        assert p.has['stone'] + 2*made == harvested['stone']
        days.append(dict(day=day, slots=slots, closing=p.has[E], stock_adjusted=p.has[E]+stock[E],
                         costs=dict(costs), stock=stock, harvested=dict(harvested),
                         growth=dict(growth), potential=dict(available),
                         clipped={k:available[k]-growth[k] for k in SITES},
                         inventory={k:p.has[k] for k in ('metal','stone','kit')},
                         wear=w.used['kit'], empty=empty, skipped=skipped,
                         weather=deepcopy(w.trouble)))
    return days


def compare():
    """Return all audited paths and kit contrasts. No path is chosen by its endpoint."""
    rows = []
    reference = None
    for regrow in (0, 1, 100):
        for skip in ((False, True) if regrow == 0 else (False,)):
            for floor in (True, False):
                paths = {r: path(r, regrow, floor, skip) for r in ROUTES}
                for series in paths.values():
                    weather = [d['weather'] for d in series]
                    if reference is None:
                        reference = weather
                    assert reference == weather
                contrasts = {}
                for control in ('unaided', 'zero'):
                    for metric in ('closing', 'stock_adjusted'):
                        diffs = [a[metric]-b[metric] for a, b in zip(paths['kit'], paths[control])]
                        contrasts[control+'_'+metric] = dict(
                            first_lead=next((d for d, v in enumerate(diffs, 1) if v > 0), None),
                            final=diffs[-1], daily=diffs)
                rows.append(dict(regrow=regrow, skip=skip, floor=floor, paths=paths, contrasts=contrasts))
    return rows


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    import json
    print(json.dumps(compare()))
