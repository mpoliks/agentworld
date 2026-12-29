"""Private energy receipts on synthetic, disposable loopback desks only."""
from unittest.mock import patch
from check_j46 import clean, exercise, request
from check_j48 import positioned
from forks import state
from receipt_week import ReceiptWeek, table


def visit(server, page='', choice=None, status=200):
    def check(html):
        d = server.review
        show = status == 200 and bool(d.receipts)
        assert html.count('Energy receipt') == html.count('<table>') == int(show)
        if show:
            # J26 disallows all tables. Exempt only the verified receipt's tag.
            expected = table(d.receipts[-1])
            assert html.count(expected) == 1
            html = html.replace(expected, expected.replace('<table>', '', 1))
        clean(html)
    with patch('check_j46.clean', check):
        return request(server, page, choice, status)


def run(server, inherited=False, moving=False, reverse=False):
    try:
        d = server.review
        page = visit(server)
        if inherited:
            page = visit(server, page, 'switch')
        page = visit(server, page, 'amount-29')
        targets = d.day.targets
        a, b = list(targets)[:2]
        if moving:
            a = next(k for k in targets if targets[k] == 'Wick')
            b = next(k for k in targets if k != a)
        if reverse:
            a, b = b, a
        names = (targets[a], targets[b])
        page = visit(server, page, a)
        page = visit(server, page, f'second-{b}-71')
        approved = visit(server, page, 'approve')
        assert not d.receipts and not d.records
        opening = state(d.day)
        with patch('receipt_week.receipt', side_effect=ValueError('bad receipt')):
            visit(server, approved, 'resolve', 409)
        assert state(d.day) == opening and not d.receipts and not d.records
        assert d.stage == 'approved'
        visit(server, approved, 'resolve', 409)
        approved = visit(server)
        page = visit(server, approved, 'resolve')
        r = d.receipts[-1]
        assert all(name not in table(r) for name in names)
        for name, amount, line in zip(names, (29, 71), r.lines[:2], strict=True):
            failed = moving and name == 'Wick'
            assert line.reason == ('give refused' if failed else 'Sent')
            assert line.debit == (0 if failed else amount) and line.gross == 0
        for day in range(1, 8):
            assert len(d.receipts) == len(d.records) == day
            r = d.receipts[-1]
            assert r.day == d.records[-1][0]
            assert r.delegated == (d.records[-1][1] == 'delegate')
            assert r.lines[-1].closing == round(d.day.game.frames[-1]['energy'] * 100)
            assert all(x.closing == x.opening + x.gross - x.debit for x in r.lines)
            assert all(x.closing == y.opening for x, y in zip(r.lines, r.lines[1:]))
            visit(server, approved, 'resolve', 409)
            assert visit(server) == page
            if moving or day == 7:
                break
            action = ('speak', 'note', 'delegate', 'wait', 'delegate', 'wait')[day-1]
            for k in ('next', action, 'approve'):
                page = visit(server, page, k)
                assert table(r) in page
            approved = page
            page = visit(server, approved, 'resolve')
            assert table(r) not in page
        if not moving:
            assert page.count('<summary>Day ') == 7 and '<form' not in page
    finally:
        server.shutdown()


if __name__ == '__main__':
    for inherited in (False, True):
        exercise(ReceiptWeek, run, inherited)
        print('receipt week passed', inherited)
    with patch('serve.Sandbox', positioned):
        for reverse in (False, True):
            exercise(ReceiptWeek, run, False, True, reverse)
            print('moving recipient passed', reverse)
