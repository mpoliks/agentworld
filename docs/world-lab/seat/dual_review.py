"""J35. Synthetic, single-process permissions rehearsal. No transport."""
from dataclasses import dataclass
from forks import check_opening, state
from integrated import ManualDay


@dataclass(frozen=True)
class LocalReview:
    day: int
    seat: str
    observation: str
    plan: tuple
    destination: str
    purpose: str


class Rehearsal:
    def __init__(self,mode='ok'):
        if mode not in ('ok','invalid','timeout'):
            raise ValueError('unknown fixture')
        self._day=ManualDay(mode)
        self._day.choice='wait'
        self._opening=state(self._day)
        self._preview=self._day.preview()
        self.status='review'
        self._refresh()

    def _plan(self):
        return tuple(tuple(sorted(a.items())) for a in self._day.direct_plan())

    def _refresh(self):
        f=self._day
        g=f.game
        self._approved=set()
        self._choice=f.choice
        self.local=LocalReview(g.w.day,g.name,g.views[g.name]['view'],self._plan(),
                               self._preview.destination,'One synthetic neighbor decision')
        self.operator=f.preview()

    def _check(self):
        if self.status!='review':
            raise ValueError('closed')
        f=self._day
        try:
            check_opening(f.game,self._opening,f.game.views)
            if (f.choice!=self._choice or f.direct_source!='direct-fixture' or
                    self._plan()!=self.local.plan or f.preview()!=self._preview or
                    self.operator!=self._preview or f.status!='waiting' or f.records):
                raise ValueError('changed review')
        except (ValueError,KeyError,AttributeError):
            self.status='stopped'
            self._approved.clear()
            raise ValueError('stale fixture') from None

    def _authorize(self,role,review):
        self._check()
        if role not in ('local','operator') or review is not getattr(self,role):
            raise ValueError('invalid review')

    def edit(self,local,choice):
        self._authorize('local',local)
        if choice not in ('wait','note'):
            raise ValueError('unsupported choice')
        self._day.choice=choice
        self._refresh()

    def decide(self,role,review,allow):
        self._authorize(role,review)
        if allow is not True:
            self._approved.clear()
            self.status='declined'
            return
        self._approved.add(role)

    def revoke(self,role,review):
        self._authorize(role,review)
        self._refresh()

    def settle(self):
        self._check()
        if self._approved!={'local','operator'}:
            raise ValueError('two approvals required')
        self._approved.clear()
        self.status='stopped'
        f=self._day
        f.decide(self.operator,allow=True)
        f.settle(self.operator)
        self.status='settled'
        return tuple(f.game.frames[-1]['feedback'])
