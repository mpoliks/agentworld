"""Four-day physical controls. No model decisions. All balances in hundredths.

Both plans are fixed before messages arrive. Speech measures the cost of
announcing a route and cannot have caused the initial route choice.
"""
from serve import E, Sandbox
from scripts.swarm.native.sandbox import GATHER, LIVE, STEP


def trial(split, broadcast, first):
    w = Sandbox(58177, people=2)
    seats = list(w.people.values())
    for p in seats:
        p.at = (3, 3)
    w.sites = {at: dict(what=E, left=1800, most=5000, deep=0, flow=0)
               for at in [(1, 3), (5, 3)]}
    starts = [p.has[E] for p in seats]
    for day in range(4):
        for i in [first, 1-first]:
            target = '5,3' if split and i else '1,3'
            commands = []
            if day == 0:
                if broadcast:
                    commands.append(dict(do='say', to='all', text=target))
                commands.append(dict(do='move', to=target))
            commands += [dict(do='gather') for _ in range(3-len(commands))]
            for cmd in commands:
                result = w.act(seats[i].name, cmd)
                assert not result.startswith('Not done'), result
        w.end_day()
        w.audit()
    rows = []
    for p, initial in zip(seats, starts):
        amounts = [e['got'] for e in w.log if e['kind']=='gather' and e['by']==p.name]
        assert len(amounts) == 11-int(broadcast)
        gross = sum(amounts)
        assert p.has[E] == initial + gross - 4*LIVE - 2*STEP - len(amounts)*GATHER - int(broadcast)
        rows.append((gross, p.has[E]))
    assert sum(r[0] for r in rows) + sum(s['left'] for s in w.sites.values()) == 3600
    return tuple(rows)


def offline():
    for split in (False, True):
        for broadcast in (False, True):
            a = trial(split, broadcast, 0)
            b = trial(split, broadcast, 1)
            assert a == b[::-1]
            if split:
                assert a[0] == a[1]
            print('split', split, 'broadcast', broadcast, 'first 0', a, 'first 1', b)


if __name__ == '__main__':
    offline()
