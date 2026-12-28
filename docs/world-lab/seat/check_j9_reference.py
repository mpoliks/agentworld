"""Independent synthetic native day with no mock dispatch."""
from settlement import Day
from serve import collect


def reference():
    f=Day()
    g=f.game
    w=g.w
    orders={n:collect(v) for n,v in g.views.items() if n not in (g.name,f.seat)}
    orders[g.name]=[dict(do='remember',text='new_direct_note')]
    orders[f.seat]=[dict(do='remember',text='invented_reply')]
    names=list(w.people)
    w.rng.shuffle(names)
    for n in names:
        for action in orders[n]:
            result=w.act(n,action)
            if n==g.name:
                feedback=['remember · '+result]
    w.end_day()
    w.audit()
    g.open_day(feedback)
    return f
