"""J7 offline synthetic neighbor only. No transport or live session binding."""
import json
from dataclasses import dataclass
from slots import parse
from serve import Session


@dataclass(frozen=True)
class Preview:
    branch: str
    day: int
    seat: str
    destination: str
    body: bytes


class MockNeighbor:
    def __init__(self, mode):
        self.mode = mode
        self.received = []

    def answer(self, body):
        self.received.append(body)
        if self.mode == 'timeout':
            raise TimeoutError('invented_error')
        if self.mode == 'invalid':
            return 'invented_invalid'
        return json.dumps(dict(first='remember invented_reply', second='wait', third='wait'))


class Fixture:
    def __init__(self, branch, mode='ok'):
        self.game = Session()
        self.seat = list(self.game.views)[1]
        self._neighbor = self.seat
        self.game.views[self.game.name]['view'] += '\ninvented_private'
        self.game.views[self.seat]['view'] += '\ninvented_mail'
        self.branch = branch
        self.destination = 'offline mock'
        self.model = 'fixture'
        self.mock = MockNeighbor(mode)
        self.approved = None
        self.records = {}

    def preview(self):
        if self.seat != self._neighbor:
            raise ValueError("only the designated mock neighbor")
        body = json.dumps(dict(model=self.model, rules='Return three action slots.',
                               observation=self.game.views[self.seat]['view']),
                          sort_keys=True, ensure_ascii=False).encode()
        return Preview(self.branch,self.game.w.day,self.seat,self.destination,body)

    def decide(self, preview, *, allow):
        self.approved = None
        if allow is not True:
            return
        if any(r['status']!='answered' for r in self.records.values()):
            raise ValueError('fixture stopped')
        if preview != self.preview() or preview.day in self.records:
            raise ValueError('stale or already submitted')
        self.approved = preview

    def dispatch(self, preview):
        accepted, self.approved = self.approved, None
        if accepted is None or accepted is not preview or preview != self.preview():
            raise ValueError('new approval required')
        day = preview.day
        if day in self.records:
            raise ValueError('already reserved')
        entry = dict(branch=preview.branch, seat=preview.seat, day=day,
                     controller='mock', status='unresolved')
        self.records[day] = entry
        reply = self.mock.answer(preview.body)
        try:
            actions = parse(reply)
        except (ValueError,TypeError,KeyError):
            entry['status'] = 'invalid'
            raise ValueError('invalid mock decision') from None
        entry['status'] = 'answered'
        return actions

    def public_counts(self):
        return {key:sum(r['status']==key for r in self.records.values())
                for key in ('answered','invalid','unresolved')}
