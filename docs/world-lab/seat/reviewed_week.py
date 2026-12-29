"""Opt-in local rehearsal. No launcher or changes to the exported Week."""
from copy import copy
from common_orders import snapshot
from forks import state, check_opening
from participant import Week
from review_once import Selection


class ReviewedWeek(Week):
    _selecting = False

    def _menu(self):
        desk = copy(self)
        desk.stage = 'choose'
        return (self.ticket, self.inherited, self.day.branch, self.day.opening_day,
                tuple(self.labels.items()), snapshot(desk))

    def prepare(self):
        super().prepare()
        self._initial = state(self.day)
        self._frozen = self._menu()
        self._bound = None

    def _verify(self):
        check_opening(self.day.game,self._initial,tuple(self.day.game.views))
        if self._menu()!=self._frozen:
            raise ValueError('opening changed')
        if self.stage in ('review','approved'):
            if self._bound!=(self.day.choice,self.day.attempts,self.day.decision()):
                raise ValueError('selection changed')

    def choose(self,token,choice):
        if self._selecting:
            return super().choose(token,choice)
        if token!=self.token or choice not in self.options():
            raise ValueError('stale choice')
        if choice in ('decline','revoke','change'):
            super().choose(token,choice)
            self._bound = None
            return
        if choice in ('next','switch'):
            return super().choose(token,choice)
        self._verify()
        if self.stage=='choose' or choice.startswith('count-'):
            count = None
            if self.stage=='review':
                count = int(choice[6:])
                choice = self.day.choice
                super().choose(token,'change')
            bundles = [b for b in self._frozen[-1][1] if b.key==choice
                       and (count is None or b.gathers==count)]
            if not bundles:
                raise ValueError('missing bundle')
            bundle = bundles[-1]
            selection = Selection(self,bundle)
            self._selecting = True
            try:
                selection.review(self,bundle)
            finally:
                self._selecting = False
            self._bound = (bundle.key,bundle.gathers,self.day.decision())
            self._verify()
            return
        super().choose(token,choice)

    def resolve_day(self):
        if self.stage!='approved':
            raise ValueError('approval required')
        self._verify()
        super().resolve_day()
        self._bound = None
