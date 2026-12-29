"""Synthetic projection regression checks."""
from unittest.mock import patch
from integrated import Desk, ManualDay
from check_j17 import resolve
from forks import state
from projection import project, panel
from serve import E
from journal import must_fail


if __name__=='__main__':
    for plan in ('wait','note'):
        d=Desk()
        resolve(d,plan)
        control=ManualDay()
        control.choice=plan
        control.game.advance(1,control.direct_plan())
        before=state(d.day),state(control)
        assert d.history==project(d.day.game,control.game,d.day.seat)
        assert before==(state(d.day),state(control))
        assert d.comparison=={n:p.has[E] for n,p in control.game.w.people.items()}
        totals=[sum(p.has[E] for p in d.day.game.w.people.values()),sum(d.comparison.values())]
        for day,pair in enumerate(d.history,2):
            for i,row in enumerate(pair):
                totals[i]+=row.gathered-row.spent
                assert row.day==day and row.held==totals[i]
        html=panel(d.history)
        assert html.count('<details open>')==2 and 'invented' not in html
        assert html.encode() in d.render()==d.render()
        assert len(d.day.mock.received)==1
        control.game.w.rng.random()
        must_fail(lambda:project(d.day.game,control.game,d.day.seat))
        with patch('integrated.project',side_effect=ValueError('unmatched')):
            other=Desk()
            resolve(other,plan)
            assert b'Projection unavailable' in other.render()
            assert state(other.day)==before[0] and other.comparison==d.comparison
            assert len(other.day.mock.received)==1
    print('J18 projection checks passed')
