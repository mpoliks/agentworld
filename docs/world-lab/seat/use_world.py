"""USE. Inherited stock on morning one, no simulated predecessor decisions."""
from copy import deepcopy
from make_action import PARTS, Productive, action
from open2_world import advance
from scripts.swarm.native.sandbox import E, dist

HOME = ((3, 3), (4, 3), (3, 4))
ENERGY = ((2, 3), (5, 3), (3, 5))
RAW = {(2, 2): 'metal', (4, 4): 'stone'}


def setup(seed, effective):
    w = Productive(seed, people=3, effective=effective, floor=True)
    w.separated = False
    sites = {at: E for at in ENERGY}
    sites.update(RAW)
    w.sites = {at: dict(what=k, left=4500, most=5000, deep=0, flow=330)
               for at, k in sites.items()}
    # Native audit expresses embedded matter per hundredth in thousandths.
    # No creator, invention event, manufacturing cost or prior action.
    w.designs['kit'] = {
        'text': 'kit', 'from': PARTS.copy(), 'parts': {'metal': 1000, 'stone': 2000},
        'level': 1, 'helps': 'gather energy', 'amount': 25 if effective else 0,
        'by': None, 'day': None, 'why': '',
    }
    for p, at in zip(w.people.values(), HOME, strict=True):
        p.at = at
        p.has['kit'] = 102
        w.made['metal'] += 102
        w.made['stone'] += 204
        w.bring(p, 'metal', 10)
        w.bring(p, 'stone', 20)
    w.audit()
    return w


def _check_path(w):
    # All checks run on a discarded copy, including consumption of views.
    sim = deepcopy(w)
    trace = []
    for day, expected in enumerate(((0, 2, 2), (0, 0, 2), (2, 2, 2), (2, 0, 0)), 1):
        def ask(label, view):
            x, y = ENERGY[int(label.rsplit('-', 1)[1])]
            commands = {
                1: (f'move {x},{y}', 'gather', 'gather'),
                2: ('gather', 'make kit 0.10', 'gather'),
                3: ('gather', 'gather', 'gather'),
                4: ('gather', 'gather', 'wait'),
            }
            return [action(s) for s in commands[day]]

        row = advance(sim, 'fixture', ask)
        trace.append((row['order'], row['weather']))
        assert not any(e['kind'] in ('invent', 'refused') for e in row['events'])
        for name, results in row['results'].items():
            assert tuple(r['kit_wear'] for r in results) == expected
            if day == 1:
                assert [e['got'] for e in row['events'] if e['kind'] == 'gather'
                        and e['by'] == name] == [375 if w.effective else 300]*2
            if day == 2:
                assert results[1]['inventory']['kit'] == 98
                assert results[1]['inventory_after']['kit'] == 108
                assert results[1]['energy_delta'] == -40
                assert not any(results[1]['inventory_after'][m] for m in PARTS)
        sim.audit()
    assert sim.used['kit'] == 42 and all(p.has['kit'] == 98 for p in sim.people.values())
    return trace


def offline():
    import pickle
    if not __debug__:
        raise RuntimeError('Assertions required')
    normalized, traces = [], []
    for effective in (True, False):
        w = setup(57141, effective)
        before = pickle.dumps(w)
        assert w.day == 1 and not (w.log or w.used or w.uses or w.programs)
        assert w.made == {E: 7500, 'metal': 336, 'stone': 672}
        assert len(w.sites) == 5
        copy = deepcopy(w)
        views = []
        efficacy = ('Who holds 1.00 of it is 25% better at: gather energy.'
                    if effective else 'It helps with nothing the world knows of.')
        for i, p in enumerate(w.people.values()):
            assert not (p.memory or p.news or p.mail) and p.works == 3 and p.awake
            assert p.at == HOME[i] and p.at not in w.sites and dist(p.at, ENERGY[i]) == 1
            assert p.has == {E: 2500, 'kit': 102, 'metal': 10, 'stone': 20}
            view = copy.view(p.name)
            assert view.count(efficacy) == 1 and 'Nothing reached you.' in view
            assert ' HERE' not in view and '0.02 kit' in view
            views.append(view.replace(efficacy, '[efficacy]'))
        normalized.append(views)
        traces.append(_check_path(w))
        assert before == pickle.dumps(w)
    assert normalized[0] == normalized[1] and traces[0] == traces[1]
    print('Opening ledgers, view parity, two initial and five renewed wears, matched weather passed')


if __name__ == '__main__':
    offline()
