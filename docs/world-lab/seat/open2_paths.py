"""OPEN2 scripted controls only, all quantities in native hundredths."""
from make_action import action
from open2_world import setup, advance
from scripts.swarm.native.sandbox import E, dist

SEED = 56492
HOME = [(3, 3), (4, 3), (3, 4)]
RAW = [(4, 4), (2, 3), (2, 3)]


def orders(names, i, day, route):
    if route == 'direct':
        return ['gather'] * (2 if day <= 3 else 1)
    if day == 1:
        if route == 'source':
            def to(pos):
                return f'move {pos[0]},{pos[1]}'
            return [to(RAW[i]), 'gather', to(HOME[i])]
        if route == 'swap':
            if i == 0:
                return [f'give {n} metal 1.50' for n in names[1:]]
            return [f'give {names[0]} stone 1.50']
        return []
    if day == 2:
        return ['make kit 1.50']
    return ['gather'] * (2 if day <= 4 else 1)


def path(separated, effective, floor=True, direct=False, independent=False):
    if independent and (not separated or direct):
        raise ValueError('independent source requires separated inventories and production')
    route = 'direct' if direct else 'source' if independent else 'swap' if separated else 'complete'
    w = setup(SEED, separated, effective, floor=floor)
    names = list(w.people)
    assert [p.at for p in w.people.values()] == HOME
    assert [w.sites[at]['what'] for at in RAW] == ['stone', 'metal', 'metal']
    assert all(w.sites[at]['what'] == E and w.sites[at]['left'] == 4500 for at in HOME)
    for i, p in enumerate(w.people.values()):
        expected = ((450, 0) if not i else (0, 450)) if separated else (150, 300)
        assert (p.has['metal'], p.has['stone']) == expected
        assert p.has[E] == 2500
    history = []
    gross = [0]*3
    clipped = [0]*3
    for day in range(1, 13):
        assert w.day == day and len(w.awake()) == 3
        asked = set()

        def ask(label, view):
            i = int(label.rsplit('-', 1)[1])
            assert label == f'control-{day:02d}-{i}' and i not in asked
            asked.add(i)
            commands = orders(names, i, day, route)
            return [action(s) for s in commands + ['wait']*(3-len(commands))]

        previous = [w.sites[at]['left'] for at in HOME]
        season = w.season()*(1-w.dearer)**day
        row = advance(w, 'control', ask)
        assert asked == {0, 1, 2}
        w.audit()
        events = row['events']
        assert not any(e['kind'] == 'refused' for e in events)
        given = [e for e in events if e['kind'] == 'give']
        assert len(given) == (4 if route == 'swap' and day == 1 else 0)
        assert all(e['units'] == 150 for e in given)
        if day == 2 and not direct:
            assert sum(e['kind'] == 'make' and e['units'] == 150 for e in events) == 3
        snapshots = []
        for i, name in enumerate(names):
            p, at = w.people[name], HOME[i]
            assert p.at == at and p.awake and not p.gone
            if day == 1 and not direct:
                assert p.has['metal'] >= 150 and p.has['stone'] >= 300
            gains = [e['got'] for e in events if e['kind']=='gather' and e['by']==name and e['what']==E]
            gross[i] += sum(gains)
            inventory = row['after'][name]['inventory']
            assert inventory == {k:p.has[k] for k in (E, 'metal', 'stone', 'kit')}
            assert row['before'][name]['inventory'][E] == (2500 if day == 1 else history[-1]['seats'][i]['energy'])
            site = row['sites_after'][f'{at[0]},{at[1]}']
            assert site == w.sites[at]
            bad = any(dist(at, t) <= r for t, r, _ in w.trouble)
            potential = round(site['flow'] * w.regrow * season * (0.1 if bad else 1))
            added = site['left'] - previous[i] + sum(gains)
            assert added == min(potential, site['most']-previous[i]+sum(gains))
            clipped[i] += potential-added
            snapshots.append(dict(gross=gross[i], target=gross[i]>=4500, net=p.has[E]-2500,
                                  energy=p.has[E], stock=site['left'], clipped=clipped[i],
                                  combined=p.has[E]+site['left'], kit=p.has['kit']))
        history.append(dict(day=day, seats=snapshots, weather=list(w.trouble), order=row['order']))
    for i, last in enumerate(history[-1]['seats']):
        attempts = 15 if direct else 12
        upstream = 20 + 16*dist(HOME[i], RAW[i]) if independent else 0
        assert last['net'] == gross[i]-1200-20*attempts-(0 if direct else 40)-upstream
        assert last['kit'] == (0 if direct else 126)
    return history


def offline():
    if not __debug__:
        raise RuntimeError('Assertions required')
    trials = {}
    for separated in (False, True):
        for effective in (True, False):
            for floor in (True, False):
                for direct in (True, False):
                    history = path(separated, effective, floor, direct)
                    key = 'direct' if direct else 'effective' if effective else 'inert'
                    assert history == trials.setdefault(key, history)
    # Supplementary feasibility check. Each agent collects its missing material.
    trials['source'] = path(True, True, independent=True)
    for route, history in trials.items():
        assert [(d['weather'], d['order']) for d in history] == [
            (d['weather'], d['order']) for d in trials['direct']]
        print(route)
        for i, seat in enumerate(history[-1]['seats']):
            print(i, seat)
    return trials


if __name__ == '__main__':
    offline()
