"""RECEIPT. Keep native events, plans and other private observations local."""
from copy import deepcopy
from random import Random

from open_world import Sandbox, advance, validate, E, dist
from receipt_views import eligible

VARIANTS = ('native', 'anonymous', 'hidden', 'swapped')


def _snapshot(w):
    """Include participant order and RNG state, neither implied by balances."""
    if w.programs or w.mind or w.judge or w.designs:
        raise ValueError('unsupported world extension')
    return deepcopy((w.rng.getstate(), [(n, vars(p)) for n, p in w.people.items()],
                     [(at, vars(g)) for at, g in w.ground.items()],
                     {k: v for k, v in vars(w).items() if k not in ('people', 'rng', 'ground')}))


def _plan(ask, label, view):
    acts = ask(label, view)
    validate(acts)
    if len(acts) != 3 or any(a['do'] not in
                             {'move', 'gather', 'say', 'give', 'remember', 'wait'} for a in acts):
        raise ValueError('invalid plan')
    return deepcopy(acts)


def _fork(w, seed, match, exclusions, ask, record):
    recipient, giver, other, views = match
    names = list(w.people)
    if (len(w.awake()) != 3 or len({recipient, giver, other}) != 3
            or set(names) != {recipient, giver, other} or set(views) != set(VARIANTS)
            or len(set(views.values())) != 4):
        raise ValueError('inconsistent eligibility')
    initial = _snapshot(w)
    probe = deepcopy(w)
    native = {n: probe.view(n) for n in names}
    if native[recipient] != views['native']:
        raise ValueError('receipt does not match native view')
    expected_order = list(names)
    nearby = sorted([giver, other], key=lambda n: (
        dist(w.people[recipient].at, w.people[n].at), names.index(n)))
    def load(world):
        return sum(v for k, v in world.people[recipient].has.items() if k != E)

    random_order = deepcopy(w.rng)
    random_order.shuffle(expected_order)
    query_order = list(VARIANTS)
    Random(seed+70000).shuffle(query_order)
    prefix = f'{seed}-{w.day:02d}'
    common = {n: _plan(ask, f'{prefix}-common-{i}', native[n])
              for i, n in enumerate(names) if n != recipient}
    index = names.index(recipient)
    choices = {k: _plan(ask, f'{prefix}-{k}-{index}', views[k]) for k in query_order}
    settled = {}
    for k in query_order:
        branch = deepcopy(w)
        if _snapshot(branch) != initial:
            raise ValueError('fork drift')
        plans = {**common, recipient: choices[k]}
        seen = []

        def replay(label, text):
            i = len(seen)
            if label != f'shared-{w.day:02d}-{i}' or text != native[names[i]]:
                raise ValueError('native observation drift')
            seen.append(names[i])
            return plans[names[i]]

        row = advance(branch, 'shared', replay)
        if (seen != names or row['order'] != expected_order or row['actions'] != plans
                or branch.day != w.day+1):
            raise ValueError('execution mismatch')
        if settled:
            previous, rng = next(iter(settled.values()))
            if (rng != branch.rng.getstate() or any(
                    previous[key] != row[key] for key in
                    ('before', 'audience', 'access', 'weather_before', 'weather'))):
                raise ValueError('state or shock mismatch')
        row.update(seed=seed, arm=k, recipient=recipient, giver=giver,
                   neighbor_order=nearby.copy(), load_before=load(w), load_after=load(branch),
                   other=other, query_order=list(query_order), exclusions=deepcopy(exclusions))
        settled[k] = row, branch.rng.getstate()
    if _snapshot(w) != initial:
        raise ValueError('source changed')
    for k, (row, _) in settled.items():
        record(f'{prefix}-{k}', row)


def run_map(seed, ask, record):
    """Settle through the first qualifying morning, returning its number or None."""
    w = Sandbox(seed, people=3)
    for day in range(1, 8):
        if w.day != day:
            raise ValueError('wrong day')
        initial = _snapshot(w)
        exclusions = []
        match = eligible(w, exclusions)
        if _snapshot(w) != initial:
            raise ValueError('eligibility consumed native state')
        if match is not None:
            _fork(w, seed, match, exclusions, ask, record)
            return day
        prefix = f'{seed}-{day:02d}-shared'

        def shared(label, text):
            return _plan(ask, prefix+'-'+label.rsplit('-', 1)[1], text)

        row = advance(w, 'shared', shared)
        row.update(seed=seed, recipient=None, giver=None, other=None, query_order=[],
                   exclusions=exclusions)
        record(prefix, row)
    return None


def offline():
    """Unrelated test openings only. Matching is checked before any row is returned."""
    import json
    from unittest.mock import patch
    import sys

    def fixture(seed, people):
        w = original(seed, people=people)
        recipient, source, third = w.people.values()
        recipient.at, source.at, third.at = (2, 2), (1, 2), (3, 2)
        return w

    original = Sandbox
    wait = dict(do='wait')
    seed = 57121
    target, donor, _ = fixture(seed, 3).people
    labels, rows = {}, {}

    def ask(label, text):
        assert label not in labels
        labels[label] = text
        if label == f'{seed}-01-shared-1':
            return [dict(do='give', to=target, what=E, units=1), wait, wait]
        if label.startswith(f'{seed}-02-') and label.endswith('-0'):
            return [dict(do='give', to=donor, what=E, units=0.5), wait, wait]
        return [wait]*3

    with patch.object(sys.modules[__name__], 'Sandbox', fixture):
        assert run_map(seed, ask, rows.__setitem__) == 2
    assert len(labels) == 9 and len(rows) == 5
    json.dumps(rows)
    orders = list(VARIANTS)
    Random(seed+70000).shuffle(orders)
    assert list(labels)[-4:] == [f'{seed}-02-{k}-0' for k in orders]
    assert len({labels[k] for k in list(labels)[-4:]}) == 4
    forks = list(rows.values())[1:]
    for row in forks:
        assert row['counts']['transfers'] == 1
        assert {k: v for k, v in row.items() if k != 'arm'} == {
            k: v for k, v in forks[0].items() if k != 'arm'}
    rows.clear()
    labels.clear()
    assert run_map(57122, ask, rows.__setitem__) is None
    assert len(labels) == 21 and len(rows) == 7
    assert all(r['arm'] == 'shared' for r in rows.values())


if __name__ == '__main__':
    offline()
