"""One morning, energy gifts only. Test information loss and a free control."""
from itertools import permutations
from serve import E,Sandbox

def rows(side, pooled=False, missing=False):
    if missing:
        blocks=[[40], [2]] if side==0 else [[], [40,2]]
    else:
        blocks=[[40],[20,2]] if side==0 else [[10],[50,2]]
    blocks += [[2]*3 for _ in range(3)]
    if not pooled: return blocks
    return [[sum(b)] if b else [] for b in blocks]

def run(blocks,note=False):
    w=Sandbox(58741,people=6)
    receiver,*donors=w.people.values()
    for p in w.people.values(): p.at=(3,3)
    before=w.view(receiver.name)
    if note:
        w.act(receiver.name,dict(do='remember',text='Opening 25.00'))
    for p,amounts in zip(donors,blocks,strict=True):
        assert len(amounts)<=3
        for n in amounts:
            outcome=w.act(p.name,dict(do='give',to=receiver.name,what=E,units=n/100))
            assert not outcome.startswith('Not done')
    assert len(receiver.news)==sum(map(len,blocks))
    w.end_day()
    w.audit()
    view=w.view(receiver.name)
    assert view.count('gave you')==min(10,sum(map(len,blocks)))
    assert not receiver.news
    assert receiver.has[E]==2400+sum(map(sum,blocks))-10*note
    return before,view,tuple(2400-p.has[E] for p in donors),receiver.has[E]

def visible(blocks,order):
    return [(i,n) for i in order for n in blocks[i]][-10:]

def check():
    for missing in (False,True):
        for note in (False,True):
            pairs=[]
            for pooled in (False,True):
                inputs=[rows(i,pooled,missing) for i in (0,1)]
                a,b=[run(x,note) for x in inputs]
                assert a[0]==b[0] and a[2]!=b[2] and a[3]==b[3]
                assert (a[1]==b[1])== (not pooled)
                assert [*map(sum,inputs[0])]==list(a[2])
                assert [*map(sum,inputs[1])]==list(b[2])
                pairs.append((a[2:],b[2:]))
                aliases=sum(visible(inputs[0],p)==visible(inputs[1],p) for p in permutations(range(5)))
                assert aliases==(0 if pooled else 6)
                print('vary participation',missing,'note',note,'pool',pooled,'ties',aliases,'/120')
            assert pairs[0]==pairs[1]

if __name__=='__main__': check()
