"""Synthetic Sandbox journal forks. No live session integration."""
from copy import deepcopy
import json
from types import SimpleNamespace
from handoff import Rehearsal
from journal import digest, must_fail


def state(book):
    g = book.game
    w = g.w
    if w.programs or w.ground or w.designs or w.judge or w.mind:
        raise ValueError('unsupported world extension')
    return deepcopy((g.name, g.views, g.frames, w.rng.getstate(),
                     {k: v for k, v in vars(w).items() if k not in ('rng','people')},
                     [(name, vars(p)) for name, p in w.people.items()]))


def check_opening(game,expected,roster):
    """The cached views in state()[1] are a dict. Equality ignores iteration order."""
    keys=tuple(expected[1])
    if (tuple(roster)!=keys or tuple(game.views)!=keys or
            state(SimpleNamespace(game=game))!=expected):
        raise ValueError('different pre-shuffle state or roster')


def fork(parent):
    rows = list(parent.db.execute('SELECT day,entry,result FROM days ORDER BY day'))
    if parent.pending or len(rows) != len(parent.history):
        raise ValueError('unresolved or stale journal')
    child = Rehearsal(None)
    try:
        for (day, text, result), original in zip(rows, parent.history):
            entry = json.loads(text)
            if not result or entry != original or day != original['day']:
                raise ValueError('unsettled or changed record')
            source = entry['source']
            child.advance(day, source, None if source == 'collector' else entry['acts'])
            if child.history[-1] != entry or digest(child.game, entry) != result:
                raise ValueError('controller or engine drift')
        if state(child) != state(parent) or child.game.token == parent.game.token:
            raise ValueError('inheritance mismatch')
        return child
    except Exception:
        child.db.close()
        raise


def check_shocks(*books):
    for book in books:
        book.game.w.audit()
    if len({(tuple(b.game.views), tuple(b.game.w.trouble),
             b.game.w.rng.getstate()) for b in books}) != 1:
        raise ValueError('unmatched roster or shocks')


if __name__ == '__main__':
    direct = 'direct-fixture'
    root = Rehearsal(None)
    root.advance(1, direct, [{'do':'remember','text':'synthetic'}])
    root.advance(2, 'collector')
    opening = state(root)
    writes = root.db.total_changes
    a, b, c = [fork(root) for _ in range(3)]
    assert len({x.game.token for x in (a,b,c,root)}) == 4
    a.advance(3, direct, [])
    b.advance(3, 'collector')
    c.advance(3, direct, deepcopy(b.history[-1]['acts']))
    assert b.history[-1]['source'] != c.history[-1]['source']
    assert state(b) == state(c)
    check_shocks(a,b,c)
    for branch in (a,b,c):
        branch.advance(4, direct, [])
    check_shocks(a,b,c)
    assert state(b) == state(c)
    assert state(root) == opening and root.db.total_changes == writes
    with root.db:
        root.db.execute("INSERT INTO days VALUES(3,'{}',NULL)")
    must_fail(lambda: fork(root))
    with a.db:
        a.db.execute("UPDATE days SET result='changed' WHERE day=1")
    must_fail(lambda: fork(a))
    b.pending = True
    must_fail(lambda: fork(b))
    for book in (a,b,c,root):
        book.db.close()
    print('J4 synthetic fork checks passed')
