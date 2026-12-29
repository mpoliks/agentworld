"""J36. Fixed two-day synthetic fixture only. No transport or external inputs."""
from copy import deepcopy
from dataclasses import dataclass
from dual_review import Rehearsal,ManualDay
from participant import BROADCAST
from forks import state


@dataclass(frozen=True)
class Disclosure:
    source: str
    recipient: str
    day: int
    destination: str
    purpose: str
    line: str


class FirstDay(ManualDay):
    def direct_plan(self):
        if self.choice=='speak':
            return [dict(do='say',to='all',text=BROADCAST)]
        return super().direct_plan()


class Delayed:
    def __init__(self,*,silent=False,mode='ok'):
        if type(silent) is not bool or mode not in ('ok','timeout','invalid'):
            raise ValueError('unsupported fixture')
        self._mode=mode
        self._silent=silent
        self._prior=None
        self._begin(FirstDay(),'wait' if silent else 'speak')

    def _begin(self,f,choice):
        r=Rehearsal()
        f.choice=choice
        r._day=f
        r._opening=state(f)
        r._preview=f.preview()
        r._refresh()
        self._review=r
        self._reset()

    @property
    def disclosure(self):
        return self._disclosure

    def _reset(self):
        self._released=False
        self._disclosure=None
        if self._prior is None:
            return
        f=self._review._day
        raw=f.game.views[f.seat]['view']
        lines=[s for s in raw.splitlines() if BROADCAST in s]
        if self._silent and not lines:
            return
        expected=f'- {f.game.name} said to all near (day 1): {BROADCAST}'
        if self._silent or lines!=[expected]:
            self._review.status='stopped'
            raise ValueError('unexpected speech history')
        self._disclosure=Disclosure(f.game.name,f.seat,2,f.destination,
                                   'One synthetic neighbor decision',expected)

    def advance(self):
        r=self._review
        if self._prior is not None or r.status!='settled':
            raise ValueError('continuation unavailable')
        self._prior=r._day
        f=ManualDay(self._mode)
        f.game=deepcopy(self._prior.game)
        f.opening_day=f.game.w.day
        f.branch='synthetic-followup'
        self._begin(f,'wait')

    def review(self,role):
        r=self._review
        r._check()
        if role=='local':
            return r.local
        if role=='disclosure' and self._disclosure is not None:
            return self._disclosure
        if role=='operator' and (self._disclosure is None or self._released):
            return r.operator
        raise ValueError('review unavailable')

    def decide(self,role,ticket,allow):
        if ticket is not self.review(role):
            raise ValueError('wrong review')
        if role=='disclosure':
            if allow is True:
                self._released=True
            else:
                self._review.decide('local',self._review.local,False)
                self._released=False
            return
        self._review.decide(role,ticket,allow)

    def revoke(self,role,ticket):
        if ticket is not self.review(role):
            raise ValueError('wrong review')
        self._review.revoke('local',self._review.local)
        self._reset()

    def settle(self):
        self.review('operator')
        return self._review.settle()
