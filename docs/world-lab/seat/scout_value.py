"""SCOUT. Two days, three commands per day. Exactly one distant site rich,
common knowledge. Fixed stocks, no programs, no other use for sender's slot.
"""
from serve import E, Sandbox
from slots import action


def trial(policy, east_rich, home=4500):
    w = Sandbox(57843, people=2)
    p, q = w.people.values()
    p.at, q.at = (1, 1), (3, 1)
    w.sites = {at: dict(what=E, left=n, most=5000, deep=0, flow=0)
               for at, n in [((1, 1), home), ((7, 1), 4500 * east_rich),
                             ((1, 7), 4500 * (not east_rich))]}
    east = 'energy at 7,1 (45.00 there)'
    start = w.view(p.name)
    assert 'energy at 7,1' not in start and 'energy at 1,7' not in start
    seen = w.view(q.name)
    assert 'energy at 7,1' in seen and 'energy at 1,7' not in seen
    if policy == 'report':
        word = 'east' if east in seen else 'south'
        w.act(q.name, action(f'say {p.name} {word}'))

    def day(commands):
        assert len(commands) == 3 and not w.programs
        for cmd in commands:
            result = w.act(p.name, action(cmd))
            assert not result.startswith('Not done'), result
        w.end_day()

    g = 'gather'
    day({'report': [g]*3, 'scout': [g,g,'move 3,3'],
         'late':[g,g,'move 7,1'], 'depart': ['move 7,1',g,g], 'home': [g]*3}[policy])
    view = w.view(p.name)
    if policy == 'report':
        assert (': east' in view) != (': south' in view)
        go_east = ': east' in view
    else:
        go_east = east in view
    if policy == 'home' or (policy in ('depart','late') and 'energy at 7,1 (0.00 there)' not in view):
        day([g]*3)
    else:
        day(['move 7,1' if go_east else 'move 1,7',g,g])
    return p.has[E], w.uses['speaking']


if __name__ == '__main__':
    for policy, expected in [('report',(3652,3652)), ('scout',(3372,3372)),
                             ('depart',(3652,2724)), ('home',(3980,3980))]:
        for rich, amount in zip((True, False), expected):
            result = trial(policy, rich)
            print(policy, rich, result)
            assert result == (amount, int(policy == 'report'))
