"""J9. One invented day only. The mock never contacts a provider."""
from collections import Counter
from copy import deepcopy
from consent import Fixture
from forks import state
from types import SimpleNamespace
from serve import collect, validate


class Day(Fixture):
    direct_source="direct-fixture"

    def __init__(self, mode='ok'):
        super().__init__('synthetic-day', mode)
        self.opening_day = self.game.w.day
        self.status = 'waiting'
        self.controllers = {}

    def direct_plan(self):
        return [dict(do='remember',text='new_direct_note')]

    def settle(self, ticket):
        if self.status!='waiting' or self.approved is None or self.approved is not ticket:
            raise ValueError('no active one-day approval')
        g = deepcopy(self.game)
        if g.w.day!=self.opening_day or len(g.views)!=8 or self.preview()!=ticket:
            raise ValueError('stale fixture')
        orders = {}
        sources = {}
        for n,view in g.views.items():
            if view['day']!=self.opening_day or view['name']!=n:
                raise ValueError('mixed opening')
            if n==self.seat:
                sources[n]='mock'
            elif n==g.name:
                orders[n]=self.direct_plan()
                validate(orders[n])
                sources[n]=self.direct_source
            else:
                orders[n]=collect(view)
                sources[n]='collector'
        self.status='dispatching'
        try:
            orders[self.seat]=self.dispatch(ticket)
            for acts in orders.values():
                validate(acts)
            mock_orders=deepcopy(orders[self.seat])
            order=list(g.views)
            opening=state(SimpleNamespace(game=g))
            g.w.rng.shuffle(order)
            feedback=[]
            for n in order:
                for a in orders[n]:
                    result = 'Waited.' if a['do']=='wait' else g.w.act(n,a)
                    if n==g.name:
                        feedback.append(a['do']+' · '+result)
            g.w.end_day()
            g.open_day(feedback)
            g.w.audit()
        except Exception:
            self.status='stopped'
            raise
        self.game=g
        self.mock_orders=mock_orders
        self.opening_state=opening
        self.execution_order=tuple(order)
        self.controllers=sources
        self.status='settled'
        return dict(Counter(sources.values()))
