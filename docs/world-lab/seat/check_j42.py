from copy import deepcopy
from common_orders import snapshot
from review_once import Selection
from participant import Week
from journal import must_fail
from forks import state


def change(d,kind):
    g = d.day.game
    if kind=='day':
        g.w.day+=1
    elif kind=='branch':
        d.day.branch+='-different'
    elif kind=='label':
        d.labels['wait']='different'
    elif kind=='menu':
        d.labels.pop('note')
    elif kind=='roster':
        g.views[g.name]=g.views.pop(g.name)
    elif kind=='text':
        g.views[g.name]['view']+='!'
        g.frames[-1]['view']=g.views[g.name]['view']
    elif kind=='rng':
        g.w.rng.random()
    elif kind=='token':
        d.token+='!'


for inherited in (False,True):
    desk=Week(two_days=True)
    if inherited:
        desk.choose(desk.token,'switch')
    _,menu=snapshot(desk)
    delegate=next(b for b in menu if b.key=='delegate')
    manual=next(b for b in menu if b.key!='delegate' and b.slots==delegate.slots)
    for b in menu:
        d=deepcopy(desk)
        old=state(d.day)
        invite=Selection(d,b)
        invite.review(d,b)
        assert d.stage=='review' and d.day.choice==b.key
        assert d.day.approved is None and not d.records and old==state(d.day)
        must_fail(lambda:invite.review(d,b))
        must_fail(lambda:d.choose(d.token,'resolve'))
    for kind in ('day','branch','label','menu','roster','text','rng','token',
                 'cancel','desk','controller'):
        d=deepcopy(desk)
        invite=Selection(d,delegate)
        change(d,kind)
        if kind=='cancel':
            invite.cancel()
        attempt=deepcopy(d) if kind=='desk' else d
        choice=manual if kind=='controller' else delegate
        must_fail(lambda:invite.review(attempt,choice))
        must_fail(lambda:invite.review(d,delegate))
        assert d.stage==attempt.stage=='choose' and not d.records and not attempt.records
    print(len(menu),'review-only choices and 11 rejection cases passed')
