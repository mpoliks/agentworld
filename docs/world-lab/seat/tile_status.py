"""Experimental description from the same cached local frame, no extra view."""
from html import escape
from receipt_week import ReceiptWeek

def current(frame):
    if not frame['awake']: return 'No current local sight.'
    x,y=frame['at']
    prefix=f'Current tile ({x},{y}) · '
    here=[s for s in frame['sites'] if tuple(s['at'])==(x,y)]
    if not here:return prefix+'no resource site'
    s,=here
    return prefix+f"{s['what']} site · surface stock {s['left']:.2f}"

class TileWeek(ReceiptWeek):
    def render(self):
        page=super().render().decode()
        anchor='<details open><summary>Local observation'
        if page.count(anchor)!=1:raise ValueError('ambiguous location')
        return page.replace(anchor,'<p>'+escape(current(self.day.game.frames[-1]))+'</p>'+anchor,1).encode()

def offline():
    from serve import Sandbox,observe
    from check_j41 import choose,state
    w=Sandbox(59212,people=2)
    a,b=w.people.values()
    a.at,b.at=(3,3),(3,4)
    for n,ending in [(None,'no resource site'),(0,'energy site · surface stock 0.00'),
                     (351,'energy site · surface stock 3.51')]:
        w.sites={(2,3):dict(what='energy',left=4000,most=5000,deep=0,flow=0)}
        if n is not None:w.sites[a.at]=dict(what='energy',left=n,most=5000,deep=0,flow=0)
        frame=observe(w,a.name)
        assert current(frame).endswith(ending)
        assert (' HERE' in frame['view'])==(n is not None)
    for inherited in (False,True):
        d=TileWeek(two_days=True)
        if inherited:choose(d,'switch')
        for key in ('','delegate','approve','resolve','next'):
            if key:choose(d,key)
            before=state(d.day)
            assert d.render().decode().count(escape(current(d.day.game.frames[-1])))==1
            assert state(d.day)==before
if __name__=='__main__': offline()
