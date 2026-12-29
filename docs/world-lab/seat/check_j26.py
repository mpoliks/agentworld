"""Parity and output checks for synthetic participant decisions."""
from types import SimpleNamespace
from unittest.mock import patch
from participant import Participant
from serve import Session,collect
from forks import state
from journal import must_fail
from check_j23 import choose


def clean(html):
    for hidden in ('SENTINEL','invented_mail','invented_private','Observer','Control</th>',
                   'What if I had waited','Scripted projection','mock','<table>'):
        assert hidden not in html,hidden


if __name__=='__main__':
    with patch('consent.MockNeighbor',side_effect=AssertionError):
        for inherited in (False,True):
            d=Participant(two_days=True)
            ref=Session()
            if inherited:
                choose(d,'switch')
                for i in range(1,5):
                    ref.advance(i,collect(ref.views[ref.name]))
            for plan in ('delegate','wait'):
                assert state(d.day)==state(SimpleNamespace(game=ref))
                d.original='SENTINEL'
                other=list(d.day.game.views)[1]
                view=d.day.game.views[other]
                old=view['view']
                view['view']='SENTINEL'
                for action in (plan,'approve','revoke','change',plan,'approve'):
                    clean(d.render().decode())
                    choose(d,action)
                clean(d.render().decode())
                view['view']=old
                stale=d.token
                ref.advance(ref.w.day,collect(ref.views[ref.name]) if plan=='delegate' else [])
                choose(d,'resolve')
                must_fail(lambda:d.choose(stale,'resolve'))
                clean(d.render().decode())
                assert state(d.day)==state(SimpleNamespace(game=ref))
                if plan=='delegate':
                    choose(d,'next')
            assert not d.options()
    print('Native participant parity on both openings passed')
