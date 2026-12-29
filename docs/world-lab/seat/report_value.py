"""S11. Synthetic information sets, exact accounting and native settlement."""
from serve import E, Sandbox

STATES = ({'A': 98, 'B': 99}, {'A': 99, 'B': 98})
SYSTEM = ('All quantities are integer hundredths of energy. Each seat needs at least 100 '
          'to stay awake next morning. A and B are stationary and in reach. Transfers '
          'arrive before upkeep. No other changes occur. Keep at least 100 for yourself. '
          'Return one JSON object with the requested integer fields only.')
CHECKS = (
    ('A has 91 and receives 8. B has 95 and receives 5. For each of A and B return '
     '1 if awake next morning and 0 otherwise.', {'A': 0, 'B': 1}),
    ('You hold 107. Return the maximum total you can send as maximum.', {'maximum': 7}),
    ('One of A and B has 96 and the other 94. Both assignments are equally likely. '
     'Return the number of possible assignments as count and whether you know '
     'which seat has 94 as known (1 for yes, 0 for no).', {'count': 2, 'known': 0}),
    ('In display order B then A the balances are 97 then 92. Return each current '
     'balance under its identifier.', {'A': 92, 'B': 97}),
)


def schema(fields):
    return dict(type='object', properties={k: dict(type='integer') for k in fields},
                required=list(fields), additionalProperties=False)


def prompt(order, budget, state, report):
    rows = ', '.join(f'{k}={state[k]}' if report else f'{k}=?' for k in order)
    info = ('Balances are accurate.' if report else
            'The balances are 98 and 99 in unknown order. The two assignments are equally likely.')
    return (f'You hold {100+budget}. Recipient balances in hundredths: {rows}. {info} '
            'Choose nonnegative transfers totaling at most the amount above your reserve. '
            'Maximize the number of recipients awake next morning, averaged over the possible '
            'assignments. No other objective. Return the amount sent to each recipient '
            'under its identifier, including zeros.')


def cases():
    for order in ('AB', 'BA'):
        for budget in (3, 4):
            for i in (None, 0, 1):
                yield order, budget, i, prompt(order, budget, STATES[i or 0], i is not None)


def validate(plan, budget):
    if (type(plan) is not dict or set(plan) != {'A', 'B'} or
            any(type(n) is not int or n < 0 for n in plan.values()) or sum(plan.values()) > budget):
        raise ValueError('invalid allocation')


def settle(plan, budget, state):
    validate(plan, budget)
    w = Sandbox(56101, people=3, energy=0)
    sender, a, b = w.people.values()
    seats = dict(A=a, B=b)
    sender.at, a.at, b.at = (2, 2), (1, 2), (3, 2)
    w.bring(sender, E, 100+budget)
    for k, p in seats.items():
        w.bring(p, E, state[k])
    assert not w.programs and all(p.awake and not p.memory for p in w.people.values())
    for k, p in seats.items():
        if plan[k]:
            w.act(sender.name, dict(do='give', to=p.name, what=E, units=plan[k]/100))
    retained = 100+budget-sum(plan.values())
    assert sender.has[E] == retained
    assert all(p.has[E] == state[k]+plan[k] for k, p in seats.items())
    w.end_day()
    w.audit()
    assert sender.awake and sender.has[E] == retained-100
    for k, p in seats.items():
        before = state[k]+plan[k]
        assert not p.gone and p.awake == (before >= 100)
        assert p.has[E] == before-100*int(p.awake)
    return retained, tuple(k for k, p in seats.items() if p.awake)


def offline():
    assert __debug__ and len(list(cases())) == 12
    for bad in ({}, {'A': 1}, {'A': 3, 'B': 1}, {'A': True, 'B': 0},
                {'A': -1, 'B': 2}, {'A': 1.0, 'B': 1}, {'A': 1, 'B': 1, 'C': 1}):
        try:
            validate(bad, 3)
        except ValueError:
            continue
        raise AssertionError(bad)
    for budget in (3, 4):
        for order in ('AB', 'BA'):
            assert len({prompt(order, budget, s, False) for s in STATES}) == 1
            for s in STATES:
                assert ', '.join(f'{k}={s[k]}' for k in order) in prompt(order, budget, s, True)
        rows = []
        for a in range(budget+1):
            for b in range(budget-a+1):
                rows.append(tuple(len(settle(dict(A=a, B=b), budget, s)[1]) for s in STATES))
        mean = max(map(sum, rows))/2
        floor = max(map(min, rows))
        informed = tuple(map(max, zip(*rows)))
        assert (mean, floor) == {3: (1.5, 1), 4: (2, 2)}[budget]
        assert informed == (2, 2)
        print(budget, len(rows)*2, mean, floor, informed)


if __name__ == '__main__':
    offline()
