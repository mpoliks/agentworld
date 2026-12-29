"""Verify current-tile labels across synthetic local movement and stale forms."""
from html import escape
from check_j46 import exercise
from check_j52 import visit
from forks import state
from tile_status import TileWeek


def check_page(d, html):
    game = d.day.game
    at = game.w.people[game.name].at
    assert at == tuple(game.frames[-1]['at'])
    site = game.w.sites.get(at)
    stock = (f"{site['what']} site · surface stock {site['left']/100:.2f}"
             if site else 'no resource site')
    label = f'Current tile ({at[0]},{at[1]}) · {stock}'
    assert html.count('Current tile (') == 1
    assert '<p>'+escape(label)+'</p><details open><summary>Local observation' in html
    return at


def run(server, inherited):
    try:
        d = server.review
        page = visit(server)
        if inherited:
            page = visit(server, page, 'switch')
        start = check_page(d, page)
        assert start != (6, 1)
        opening = state(d.day)
        review = visit(server, page, 'site-6-1')
        approved = visit(server, review, 'approve')
        for html in (review, approved):
            assert check_page(d, html) == start
        assert state(d.day) == opening
        settled = visit(server, approved, 'resolve')
        assert check_page(d, settled) == (6, 1)
        assert len(d.records) == len(d.receipts) == 1
        for stale, command in [(approved, 'resolve'), (review, 'approve')]:
            before = state(d.day)
            error = visit(server, stale, command, 409)
            assert 'Current tile (' not in error
            fresh = visit(server)
            assert fresh == settled and check_page(d, fresh) == (6, 1)
            assert state(d.day) == before and len(d.records) == len(d.receipts) == 1
        page = settled
        for choice in ('next', 'wait', 'approve', 'resolve'):
            page = visit(server, page, choice)
            assert check_page(d, page) == (6, 1)
        assert len(d.records) == len(d.receipts) == 2
    finally:
        server.shutdown()


if __name__ == '__main__':
    for inherited in (False, True):
        exercise(TileWeek, run, inherited)
        print('current tile passed', inherited)
