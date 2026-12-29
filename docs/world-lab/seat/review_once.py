"""One in-process selection for synthetic Week fixtures. No delivery or approval."""
from copy import deepcopy
from common_orders import decode, snapshot
from forks import state, check_opening


def context(d):
    return (d.ticket, d.token, d.day.branch, d.inherited, d.day.opening_day,
            tuple(d.labels.items()), tuple(d.options().items()), snapshot(d))


class Selection:
    def __init__(self, desk, bundle):
        self._actions = decode(desk,bundle)
        self._desk = desk
        self._bundle = bundle
        self._context = deepcopy(context(desk))
        self._opening = state(desk.day)
        self._used = False

    def cancel(self):
        self._used = True

    def review(self, desk, bundle):
        if self._used:
            raise ValueError('selection already consumed')
        self._used = True
        if desk is not self._desk or bundle!=self._bundle or context(desk)!=self._context:
            raise ValueError('different desk, choice or context')
        check_opening(desk.day.game,self._opening,tuple(desk.day.game.views))
        if decode(desk,bundle)!=self._actions:
            raise ValueError('different commands')
        desk.choose(desk.token,bundle.key)
        if bundle.gathers is not None and bundle.gathers!=desk.day.attempts:
            desk.choose(desk.token,f'count-{bundle.gathers}')
        if (desk.stage!='review' or desk.day.approved is not None
                or desk.day.direct_plan()!=self._actions):
            raise ValueError('unexpected review')
