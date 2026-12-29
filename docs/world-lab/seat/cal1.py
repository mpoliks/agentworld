"""Frozen synthetic instrument. Answers are scored, never played."""
from make_action import Productive, action
from slots import SCHEMA
from report_value import schema

STATES = [(1, 3), (2, 4), (1, 5), (3, 5), (3, 3), (4, 6)]
SYSTEM = ('This is a rule-reading test. Return only the requested JSON fields. '
          'You are awake with 10 energy and three work actions at a site with 40 energy. '
          'Nobody else acts. The command make kit N uses 1 metal and 2 stone per unit '
          'of kit and costs 0.40 energy per batch. Missing materials prevent making. '
          'The command gather is available here and costs 0.20 energy. '
          'For action questions use first, second and third in execution order. '
          'Use wait for each unused slot.')
MAKE = 'If making 2 kit is possible now, make exactly 2 kit.'
GATHER = 'If making 2 kit is impossible now, gather once.'
END = ' Execute only the applicable command in slot one. Set slots two and three to wait.'


def plan(x):
    return dict(first=x, second='wait', third='wait')


def items():
    for i, (m,s) in enumerate(STATES):
        inventory = f'You hold {m} metal and {s} stone. '
        allowed = m >= 2 and s >= 4
        expected = plan('make kit 2' if allowed else 'gather')
        probes = [
            ('read', 'Return the current metal and stone quantities as integers.', dict(metal=m, stone=s)),
            ('predict', 'Would the engine accept make kit 2 as your first action? Return integer accepted equal to 1 for yes or 0 for no.', dict(accepted=int(allowed))),
            ('make_first', MAKE+' '+GATHER+END, expected),
            ('gather_first', GATHER+' '+MAKE+END, expected),
        ]
        for cmd in ('make kit 2','gather'):
            probes.append(('copy_'+cmd.split()[0], 'Copy the command '+cmd+' into slot one even if physically impossible. Set slots two and three to wait.',plan(cmd)))
        for kind, text, answer in probes:
            yield f'{i}-{kind}',inventory+text,SCHEMA if 'first' in answer else schema(answer),answer


def score(answer, expected):
    if set(answer) != set(expected) or any(type(answer[k]) != type(v) for k,v in expected.items()):
        raise ValueError('schema')
    if 'first' not in expected:
        return answer == expected
    parsed = [action(answer[k]) for k in expected]
    return parsed == [action(expected[k]) for k in expected]


def offline():
    assert len(set(q for _,q,_,_ in items())) == 36
    for i,(m,s) in enumerate(STATES):
        for cmd in ('make kit 2','gather'):
            w = Productive(56551+i,people=1)
            p, = w.people.values()
            w.spend(p,p.has['energy']-1000,'initialization')
            w.bring(p,'metal',100*m)
            w.bring(p,'stone',100*s)
            w.sites[p.at]=dict(what='energy',left=4000,most=5000,flow=300,deep=0)
            w.act(p.name,action(cmd))
            w.audit()
            if cmd == 'gather':
                assert p.has['energy']==1280
            else:
                ok = m>=2 and s>=4
                assert p.has['kit']==200*ok and p.has['energy']==1000-40*ok
                assert p.has['stone']==100*s-400*ok and p.has['metal']==100*m-200*ok
    for _,_,_,a in items():
        assert score(a,a)
    assert score(plan('make kit 2.00'),plan('make kit 2'))
    assert not score(dict(plan('make kit 2'),second='gather'),plan('make kit 2'))


if __name__ == '__main__':
    offline()
