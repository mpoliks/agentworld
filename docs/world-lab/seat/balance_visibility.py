"""Fresh Sandbox observation controls. No model calls, archives or inherited data."""
from copy import deepcopy
from serve import E, Sandbox


def observe(w, seat, expected):
    w.audit()
    assert seat.awake and seat.has[E] == expected
    text = w.view(seat.name)
    # Anchor before user-writable memory or mail. Do not parse a quoted claim.
    assert text.splitlines()[1].startswith(f'You hold {expected//100}.{expected%100:02d} energy.')
    assert seat.has[E] == expected
    return text


def costs():
    w = Sandbox(58604, people=2)
    a, b = w.people.values()
    a.at, b.at = (0, 0), (1, 0)
    w.sites = {(3, 0): dict(what=E, left=0, most=5000, deep=0, flow=0)}
    observe(w, a, 2500)
    stale = 'You hold 25.00 energy.'
    w.act(a.name, dict(do='remember', text=stale))
    w.act(a.name, dict(do='move', to='3,0'))
    w.act(a.name, dict(do='gather'))
    w.act(b.name, dict(do='give', to=a.name, what=E, units=1.27))
    w.end_day()
    first = 2500 - 24 - 20 + 127 - 110
    view = observe(w, a, first)
    assert stale in view and 'gave you 1.27 energy' in view
    w.act(a.name, dict(do='give', to=b.name, what=E, units=0.49))
    w.act(a.name, dict(do='move', to='6,0'))
    result = w.act(a.name, dict(do='give', to=b.name, what=E, units=0.35))
    assert result.startswith('Not done')
    w.end_day()
    second = first - 49 - 24 - 110
    view = observe(w, a, second)
    assert stale in view and 'gave you 1.27 energy' not in view
    # The other participant pays their own baseline upkeep on both mornings.
    assert 'gave you 0.49 energy' in observe(w, b, 2500 - 127 + 49 - 200)
    return first, second


def missing():
    w = Sandbox(58605, people=5)
    for seat in w.people.values():
        seat.at = (2, 2)
    views = []
    for first_two in ((40, 20), (10, 50), (10, 51)):
        branch = deepcopy(w)
        recipient, *others = branch.people.values()
        amounts = list(first_two) + [2]*10
        for i, amount in enumerate(amounts):
            branch.act(others[i//3].name, dict(do='give', to=recipient.name,
                                              what=E, units=amount/100))
        assert len(recipient.news) == 12
        branch.end_day()
        v = observe(branch, recipient, 2500 + sum(amounts) - 100)
        assert v.count('gave you') == v.count('gave you 0.02 energy') == 10
        views.append(v.splitlines())
    assert views[0] == views[1]
    assert [i for i,(a,b) in enumerate(zip(views[1], views[2], strict=True)) if a!=b] == [1]


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    print('successive visible balances in hundredths', costs())
    missing()
    print('three truncated receipt histories passed')
