"""One shared native opening followed by matched receipt and native histories."""
from copy import deepcopy
from dataclasses import dataclass

from ledger_receipts import render
from open_world import advance as native_advance
from serve import Sandbox


@dataclass
class Game:
    w: Sandbox
    previous: dict | None = None


def setup(seed=56801):
    return Game(Sandbox(seed, people=3))


def advance(game, arm, ask):
    w = game.w
    day = w.day
    if arm not in (('S',) if day == 1 else ('R', 'N')):
        raise ValueError('invalid ledger arm')
    prior = game.previous
    if day == 1:
        if prior is not None:
            raise ValueError('opening already has history')
    elif (prior is None or prior['day'] != day-1 or
          prior['arm'] != ('S' if day == 2 else arm)):
        raise ValueError('missing or crossed ledger history')
    names = tuple(w.people)
    inventories = {n: dict(w.people[n].has) for n in names}

    def dispatch(label, text):
        i = int(label.rsplit('-', 1)[1])
        name = names[i]
        if arm == 'R' and name in prior['actions']:
            text += '\n\n' + render(prior, name)
        return ask(f'{arm}-{day:02d}-{i}', text)

    row = native_advance(w, 'shared', dispatch)
    row['arm'] = arm
    for name in names:
        row['before'][name]['inventory'] = inventories[name]
        row['after'][name]['inventory'] = dict(w.people[name].has)
    game.previous = deepcopy(row)
    return row


def run(ask, record, checkpoint=None, seed=56801):
    def step(game, arm):
        row = advance(game, arm, ask)
        label = f"{arm}-{row['day']:02d}"
        record(label, row)
        if checkpoint is not None:
            checkpoint(label, deepcopy(game))

    base = setup(seed)
    step(base, 'S')
    games = {k: deepcopy(base) for k in ('R', 'N')}
    for day in range(2, 13):
        for arm in ('RN' if day % 2 == 0 else 'NR'):
            step(games[arm], arm)
    return games


def offline():
    import pickle
    from slots import action
    if not __debug__:
        raise RuntimeError('Assertions required')
    game = setup(57151)
    names = list(game.w.people)
    for i, p in enumerate(game.w.people.values()):
        p.at = (i, 0)
    reference = deepcopy(game.w)

    def plan(label, text):
        i = int(label.rsplit('-', 1)[1])
        orders = (('say all signal', f'give {names[1]} energy 0.12', 'wait'),
                  ('remember blue', 'wait', 'wait'),
                  ('gather', 'wait', 'wait'))
        return [action(cmd) for cmd in orders[i]]

    def snapshot(w):
        return pickle.dumps(w)

    first = advance(game, 'S', plan)
    native_advance(reference, 'shared', plan)
    assert snapshot(reference) == snapshot(game.w)
    assert first['before'][names[1]]['inventory']['energy'] == 2500
    assert first['after'][names[1]]['inventory']['energy'] == 2402
    assert game.w.people[names[1]].mail and game.w.people[names[1]].news
    for arm in 'RN':
        attempt = deepcopy(game)
        before = snapshot(attempt)

        def stop(label, text):
            if label.endswith('-2'):
                raise InterruptedError
            return plan(label, text)

        try:
            advance(attempt, arm, stop)
        except InterruptedError:
            assert snapshot(attempt) == before
        else:
            raise AssertionError('interruption ignored')

    forks = {k: deepcopy(game) for k in 'RN'}
    for day in range(2, 13):
        raw = {}
        def baseline(label, text):
            raw[int(label.rsplit('-', 1)[1])] = text
            return plan(label, text)
        native = native_advance(reference, 'shared', baseline)
        for arm in ('RN' if day % 2 == 0 else 'NR'):
            branch = forks[arm]
            def check(label, text):
                i = int(label.rsplit('-', 1)[1])
                assert label == f'{arm}-{day:02d}-{i}'
                expected = raw[i]
                if arm == 'R':
                    expected += '\n\n' + render(branch.previous, names[i])
                assert text == expected
                return plan(label, text)
            row = advance(branch, arm, check)
            assert row['events'] == native['events']
            assert snapshot(branch.w) == snapshot(reference)
    waking = setup(57152)
    sleeper = next(iter(waking.w.people.values()))
    sleeper.awake, sleeper.asleep = False, 1
    wait = lambda label, text: [action('wait') for _ in range(3)]
    shared = advance(waking, 'S', wait)
    assert sleeper.name not in shared['actions'] and sleeper.awake
    expected_raw = deepcopy(waking.w).view(sleeper.name)
    observed = {}

    def capture(label, text):
        observed[label] = text
        return wait(label, text)

    advance(waking, 'R', capture)
    assert observed['R-02-0'] == expected_raw
    print('Native day parity, isolated receipts, full inventory and interrupted day rollback passed')


if __name__ == '__main__':
    offline()
