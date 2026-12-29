"""J17. In-memory controller and presentation checks."""
from copy import deepcopy
from unittest.mock import patch
from integrated import Desk, ManualDay
from forks import state
from serve import E
from journal import must_fail


def resolve(desk,plan):
    for choice in (plan,'approve','resolve'):
        token=desk.token
        desk.choose(token,choice)
    must_fail(lambda:desk.choose(token,'resolve'))


if __name__=='__main__':
    for plan in ('wait','note'):
        d=Desk()
        expected=ManualDay()
        expected.choice=plan
        assert state(d.day)==state(expected)
        control=deepcopy(expected.game)
        control.advance(1,expected.direct_plan())
        ticket=expected.preview()
        expected.decide(ticket,allow=True)
        expected.settle(ticket)
        resolve(d,plan)
        assert d.comparison=={n:p.has[E] for n,p in control.w.people.items()}
        assert state(d.day)==state(expected)
        assert b'One scripted comparison' in d.render()==d.render()
        assert state(d.day)==state(expected) and d.day.mock.received==[d.ticket.body]
    for mode in ('invalid','timeout'):
        d=Desk(mode)
        before=state(d.day)
        resolve(d,'wait')
        assert state(d.day)==before and d.comparison is None and d.stage=='stopped'
    with patch('integrated.continuation',side_effect=ValueError('order')):
        d=Desk()
        resolve(d,'note')
        assert d.stage=='settled' and b'Control unavailable' in d.render()
        assert state(d.day)==state(expected) and d.day.mock.received==[d.ticket.body]
    print('J17 matched checks passed')
