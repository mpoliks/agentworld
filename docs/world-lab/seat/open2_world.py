"""OPEN2 private observation adapter. Native actions plus one fixed kit recipe."""
from copy import deepcopy

from make_action import Productive, validate
from open_world import reach, status as basic_status
from scripts.swarm.native.sandbox import E, HEAR, REACH

HOME = ((3, 3), (4, 3), (3, 4))
RAW = {(2, 3): 'metal', (4, 4): 'stone'}
RESOURCES = (E, 'metal', 'stone', 'kit')
ALLOWED = {'wait', 'move', 'gather', 'make', 'give', 'say', 'remember'}


def setup(seed, separated, effective, floor=True):
    w = Productive(seed, people=3, effective=effective, floor=floor)
    w.separated = separated
    sites = {at: E for at in HOME}
    sites.update(RAW)
    w.sites = {at: dict(what=k, left=4500, most=5000, deep=0, flow=330)
               for at, k in sites.items()}
    for i, p in enumerate(w.people.values()):
        p.at = HOME[i]
        if separated:
            w.bring(p, 'metal' if i == 0 else 'stone', 450)
        else:
            w.bring(p, 'metal', 150)
            w.bring(p, 'stone', 300)
    w.audit()
    return w


def inventory(p):
    return {k: p.has[k] for k in RESOURCES}


def status(w):
    rows = basic_status(w)
    for name, p in w.people.items():
        rows[name]['inventory'] = inventory(p)
    return rows


def stocks(w):
    return {f'{x},{y}': dict(site) for (x, y), site in w.sites.items()}


def ground(w):
    return {f'{x},{y}': inventory(g) for (x, y), g in w.ground.items()}


def advance(w, arm, ask):
    """Ask every awake seat once before shuffling. Never substitute a controller."""
    if (type(w) is not Productive or w.programs or w.mind or
            set(w.designs) - {'kit'} or len(w.people) != 3):
        raise ValueError('unsupported world')
    day = w.day
    order = [p.name for p in w.awake()]
    before, sites_before, ground_before = status(w), stocks(w), ground(w)
    pending = {n: (w.people[n].news, w.people[n].mail) for n in order}
    audience = {n: [x for x in reach(w, w.people[n], HEAR) if x in pending] for n in order}
    actions = {}
    try:
        views = {n: w.view(n) for n in order}
        for i, n in enumerate(w.people):
            if n not in views:
                continue
            acts = ask(f'{arm}-{day:02d}-{i}', views[n])
            validate(acts)
            if len(acts) != 3 or any(a['do'] not in ALLOWED for a in acts):
                raise ValueError('expected three OPEN2 orders')
            actions[n] = deepcopy(acts)
    except BaseException:
        for n in order:
            w.people[n].news, w.people[n].mail = pending[n]
        raise

    start = len(w.log)
    weather_before = deepcopy(w.trouble)
    results = {}
    w.rng.shuffle(order)
    for n in order:
        p = w.people[n]
        results[n] = []
        for act in actions[n]:
            item = dict(at=p.at, energy=p.has[E], inventory=inventory(p))
            if act['do'] in ('give', 'say'):
                item['within'] = reach(w, p, REACH if act['do'] == 'give' else HEAR)
            item['result'] = 'Waited.' if act['do'] == 'wait' else w.act(n, act)
            item['energy_delta'] = p.has[E] - item['energy']
            item['inventory_after'] = inventory(p)
            item['kit_wear'] = (item['inventory']['kit'] - item['inventory_after']['kit']
                                if act['do'] == 'gather' else 0)
            results[n].append(item)
    pre_upkeep, sites_pre_upkeep = status(w), stocks(w)
    w.end_day()
    w.audit()
    events = deepcopy(w.log[start:])
    counts = dict(asked=len(actions), awake_next=len(w.awake()), hidden=0,
                  visible=sum(min(len(mail), 12) for _, mail in pending.values()),
                  speech_attempts=sum(a['do'] == 'say' for acts in actions.values() for a in acts),
                  deliveries=sum(len(e['to']) for e in events if e['kind'] == 'say'),
                  transfers=sum(e['kind'] == 'give' for e in events),
                  kit_wear=sum(r['kit_wear'] for seq in results.values() for r in seq),
                  make_attempts=sum(a['do'] == 'make' for acts in actions.values() for a in acts),
                  made=sum(e['units'] for e in events if e['kind'] == 'make'))
    return dict(day=day, arm=arm, separated=w.separated, effective=w.effective, floor=w.floor,
                before=before, audience=audience, access=None, actions=actions,
                results=results, order=order, events=events, weather_before=weather_before,
                weather=deepcopy(w.trouble), hidden=dict.fromkeys(order, 0),
                pre_upkeep=pre_upkeep, after=status(w), counts=counts,
                sites_before=sites_before, sites_pre_upkeep=sites_pre_upkeep,
                sites_after=stocks(w), ground_before=ground_before, ground_after=ground(w))


def offline():
    """Unrelated synthetic controls. No hosted inference or participant inputs."""
    import json
    import pickle
    from itertools import product
    from make_action import action

    reference = None
    for separated, effective, floor in product((False, True), repeat=3):
        w = setup(57123, separated, effective, floor)
        people = list(w.people)
        assert tuple(p.at for p in w.people.values()) == HOME
        assert all(p.has['metal']+p.has['stone'] == 450 for p in w.people.values())
        assert (w.made['metal'], w.made['stone']) == (450, 900)
        assert all(s['left'] == 4500 for s in w.sites.values())
        assert len(w.sites) == 5
        w.people[people[0]].mail.append('fixture')
        before = pickle.dumps(w)

        def rejected(label, view):
            if label.endswith('-2'):
                return [dict(do='place'), action('wait'), action('wait')]
            return [action('wait')]*3

        try:
            advance(w, 'mock', rejected)
        except ValueError:
            pass
        else:
            raise AssertionError('unsupported order accepted')
        assert pickle.dumps(w) == before

        asked = {}
        def plans(label, view):
            assert label not in asked
            asked[label] = view
            return [action('make kit 1.5'), action('gather'), action('wait')]

        row = advance(w, 'mock', plans)
        json.dumps(row)
        assert list(asked) == [f'mock-01-{i}' for i in range(3)]
        assert row['counts']['made'] == (0 if separated else 450)
        assert row['counts']['kit_wear'] == (0 if separated else 6)
        assert row['counts']['visible'] == 1
        for p in w.people.values():
            assert p.has['kit'] == (0 if separated else 148)
            gross = 375 if effective and not separated else 300
            assert p.has[E] == 2500+gross-20-100-(0 if separated else 40)
        shocks = (row['order'], row['weather'], w.rng.getstate())
        if reference is None:
            reference = shocks
        assert shocks == reference

    w = setup(57124, True, True)
    a, b, c = w.people
    wait = action('wait')
    plans = [[action(f'give {b} metal 1.5'), wait, wait],
             [action(f'give {a} stone 3'), wait, wait], [wait]*3]
    row = advance(w, 'mock', lambda label, view: plans[int(label[-1])])
    assert row['counts']['transfers'] == 2
    assert row['after'][a]['inventory']['stone'] == 300
    assert row['after'][b]['inventory']['metal'] == 150
    assert row['before'][b]['inventory']['metal'] == 0
    plans = [[action('make kit 1.5'), wait, wait], [wait]*3, [wait]*3]
    row = advance(w, 'mock', lambda label, view: plans[int(label[-1])])
    assert row['counts']['made'] == 150
    assert row['after'][a]['inventory']['kit'] == 150


if __name__ == '__main__':
    offline()
