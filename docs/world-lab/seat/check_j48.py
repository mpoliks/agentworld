"""Two-recipient consent and replay on throwaway localhost ports."""
from unittest.mock import patch
from check_j41 import Sandbox
from check_j46 import request, exercise
from split_week import SplitWeek


def run(s, inherited=False, moving=False, reverse=False):
    try:
        d = s.review
        page = request(s)
        if inherited:
            page = request(s, page, 'switch')
        page = request(s, page, 'amount-29')
        targets = d.day.targets
        a, b = list(targets)[:2]
        if moving:
            a = next(k for k in targets if targets[k] == 'Wick')
            b = next(k for k in targets if k != a)
        if reverse:
            a, b = b, a
        names = [targets[a], targets[b]]
        single = request(s, page, a)
        for bad in (f'second-{a}-1', f'second-{b}-72'):
            request(s, single, bad, 409)
        assert request(s) == single
        pair = request(s, single, f'second-{b}-71')
        request(s, single, 'approve', 409)
        assert not d.day.approved and not d.records
        assert 'Total requested · 1.00 energy' in pair
        assert pair.index(f'Give {names[0]} 0.29') < pair.index(f'Give {names[1]} 0.71')
        approved = request(s, pair, 'approve')
        page = request(s, approved, 'resolve')
        request(s, approved, 'resolve', 409)
        assert len(d.records) == 1
        feedback = d.day.game.frames[-1]['feedback']
        for name, amount, result in zip(names, (0.29, 0.71), feedback, strict=True):
            expected = 'tiles away' if moving and name == 'Wick' else f'You gave {name} {amount:.2f} energy'
            assert expected in result and expected in page
        if moving:
            return
        for _ in range(6):
            for action in ('next', 'wait', 'approve', 'resolve'):
                page = request(s, page, action)
        assert page.count('<summary>Day ') == 7 and '<form' not in page
        assert request(s) == page
        for name, n in zip(names, (0.29, 0.71)):
            assert f'to={name} units={n}' in page
    finally:
        s.shutdown()


def positioned(*args, **kwargs):
    world = Sandbox(*args, **kwargs)
    next(iter(world.people.values())).at = (0, 0)
    return world


if __name__ == '__main__':
    for inherited in (False, True):
        exercise(SplitWeek, run, inherited)
        print('week passed', inherited)
    with patch('serve.Sandbox', positioned):
        for reverse in (False, True):
            exercise(SplitWeek, run, False, True, reverse)
            print('movement passed', reverse)
