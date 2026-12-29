"""Offline participant receipts for the energy-only SplitWeek. No new launcher."""
from copy import deepcopy
from dataclasses import dataclass
from math import ceil
from html import escape
from split_week import SplitWeek
from serve import E, dist
from scripts.swarm.native.sandbox import GATHER, STEP, TALK, PAGE_COST, PAGE, LIVE


@dataclass(frozen=True)
class Line:
    slot: int
    reason: str
    opening: int
    debit: int
    gross: int
    closing: int


@dataclass(frozen=True)
class Receipt:
    day: int
    position: int
    delegated: bool
    lines: tuple[Line, ...]


def receipt(before, after, decision):
    """Collectors never send to the participant. Reconstruct only this seat."""
    day, choice, commands = decision
    name = before.name
    p, q = before.w.people[name], after.w.people[name]
    if (day != before.w.day or day+1 != after.w.day or after.name != name
            or before.w.designs or q.gone or any(n for k,n in p.has.items() if k != E)):
        raise ValueError('unsupported history')
    roster = list(before.views)
    deepcopy(before.w.rng).shuffle(roster)
    balance, at = p.has[E], p.at
    lines = []
    def add(reason, debit=0, gross=0):
        nonlocal balance
        lines.append(Line(len(lines)+1, reason, balance, debit, gross, balance-debit+gross))
        balance += gross-debit
    events = [e for e in after.w.log[len(before.w.log):] if e.get('by') == name]
    for fields, e in zip(commands, events, strict=True):
        action = dict(fields)
        op = action['do']
        if e['day'] != day or op != (e['what'] if e['kind']=='refused' else e['kind']):
            raise ValueError('unmatched receipt')
        if e['kind']=='refused':
            add(op + ' refused')
        elif op=='move':
            add('Travel', STEP * dist(at,e['to']))
            at = e['to']
        elif op=='gather' and e['what']==E:
            add('Gather', GATHER, e['got'])
        elif op=='give' and e['what']==E:
            add('Sent', e['units'])
        elif op=='say':
            add('Message', ceil(TALK * len(e['text'])/100))
        elif op=='remember':
            add('Write note')
        else:
            raise ValueError('unsupported action')
    if not commands:
        add('Wait')
    if q.awake:
        add('Morning upkeep', LIVE)
        if q.memory:
            add('Memory upkeep', PAGE_COST * ceil(len(q.memory)/PAGE))
    else:
        add('Upkeep unpaid')
    if (balance != q.has[E] or at != q.at or
            balance != round(after.frames[-1]['energy']*100) or
            p.has[E] != round(before.frames[-1]['energy']*100)):
        raise ValueError('unreconciled balance')
    return Receipt(day, roster.index(name)+1, choice=='delegate', tuple(lines))


def table(r):
    source = 'Delegated collector' if r.delegated else 'Manual choice'
    rows = ''.join(f'<tr><th scope="row">{escape(l.reason)}</th><td>{l.opening/100:.2f}</td>'
                   f'<td>{l.debit/100:.2f}</td><td>{l.gross/100:.2f}</td>'
                   f'<td>{l.closing/100:.2f}</td></tr>' for l in r.lines)
    return (f'<details open><summary>Energy receipt · Day {r.day} · {source}</summary>'
            '<div style="overflow:auto"><table><thead><tr><th>Activity</th><th>Start</th>'
            '<th>Spent</th><th>Received</th><th>Left</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div></details>')


class ReceiptWeek(SplitWeek):
    def start(self, inherited):
        self.receipts = []
        super().start(inherited)

    def resolve_day(self):
        before = self.day.game
        staged = deepcopy(self)
        SplitWeek.resolve_day(staged)
        staged.receipts.append(receipt(before, staged.day.game, staged.records[-1]))
        self.__dict__.update(vars(staged))

    def render(self):
        page = super().render().decode()
        if self.receipts:
            # Show only the latest settled morning, never a forecast or live orders.
            marker = '<details open><summary>Local observation'
            page = page.replace(marker, table(self.receipts[-1])+marker, 1)
        return page.encode()


def offline():
    from check_j47 import choose, pair, Sandbox, state
    from unittest.mock import patch
    for inherited in (False,True):
        d = ReceiptWeek(two_days=True)
        if inherited: choose(d,'switch')
        assert 'Energy receipt' not in d.render().decode()
        names = pair(d,*list(d._near())[:2],29,71)
        r = d.receipts[-1]
        assert [x.debit for x in r.lines[:2]] == [29,71]
        assert not any(n in table(r) for n in names)
        for action in ('speak','note','delegate','wait','delegate','wait'):
            choose(d,'next')
            for k in (action,'approve','resolve'):
                choose(d,k)
            r = d.receipts[-1]
            assert r.lines[-1].debit == (PAGE_COST if action!='speak' else LIVE)
            assert r.delegated == (action=='delegate')
            previous = state(d.day)
            assert d.render().decode().count('Energy receipt') == 1
            assert state(d.day)==previous
        assert len(d.receipts)==7
    d=ReceiptWeek(two_days=True)
    for k in ('wait','approve'): choose(d,k)
    opening=state(d.day)
    with patch(__name__+'.receipt',side_effect=ValueError('bad receipt')):
        try:
            d.resolve_day()
        except ValueError as exc:
            assert str(exc)=='bad receipt'
        else:
            raise AssertionError('bad receipt accepted')
    assert state(d.day)==opening and not d.records and not d.receipts and d.stage=='approved'
    from serve import Session
    game=Session()
    p=game.w.people[game.name]
    game.w.sites[p.at]=dict(what=E,left=0,most=5000,deep=0,flow=0)
    game.open_day([])
    after=deepcopy(game)
    after.advance(game.w.day,[dict(do='gather')])
    decision=(game.w.day,'fixture',((('do','gather'),),))
    line=receipt(game,after,decision).lines[0]
    assert line.gross==0 and line.debit==GATHER
    after.frames[-1]['energy']+=0.01
    try:
        receipt(game,after,decision)
    except ValueError:
        pass
    else:
        raise AssertionError('unreconciled frame accepted')

    def positioned(*args,**kwargs):
        w=Sandbox(*args,**kwargs)
        next(iter(w.people.values())).at=(0,0)
        return w
    with patch('serve.Sandbox',positioned):
        d=ReceiptWeek(two_days=True)
        near=d._near()
        key=next(k for k in near if near[k]=='Wick')
        pair(d,key,next(k for k in near if k!=key),29,71)
        a,b=d.receipts[-1].lines[:2]
        assert a.reason=='give refused' and a.debit==a.gross==0 and b.debit==71


if __name__=='__main__': offline()
