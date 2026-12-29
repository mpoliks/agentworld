"""Synthetic isolated two-look test. No participants, programs or inference."""
from copy import deepcopy
from serve import E,Sandbox
from named_slots import decode

def morning(original,first,finish,price):
    """Both seats reserve two slots after their first order. Only own results return."""
    if type(price)!=int or price<0: raise ValueError('bad price')
    w=deepcopy(original)
    if w.programs or w.mind or w.judge or w.designs or w.ground: raise ValueError('unsupported')
    names=[p.name for p in w.awake()]
    if len(names)!=2 or set(first)!=set(names): raise ValueError('incomplete')
    for n in names: w.view(n)
    order=names.copy()
    w.rng.shuffle(order)
    def apply(n,a):
        x=decode(a)
        return 'Waited.' if x['do']=='wait' else w.act(n,x)
    result={n:apply(n,first[n]) for n in order}
    updates={}
    for n in names:
        p=w.people[n]
        if price: w.spend(p,price,'second look fixture')
        updates[n]=dict(result=result[n],energy=p.has[E],work=p.works,at=p.at)
    tail={n:finish(n,deepcopy(updates[n])) for n in names}
    if any(type(xs)!=list or len(xs)!=2 for xs in tail.values()):raise ValueError('slot budget')
    w.rng.shuffle(order)
    for n in order:
        for x in tail[n]: apply(n,x)
    w.end_day()
    w.audit()
    return w,updates

def offline():
    w=Sandbox(59200,people=2)
    a,b=w.people.values()
    a.at,b.at=(3,3),(3,4)
    w.sites={(2,3):dict(what=E,left=4000,most=5000,deep=0,flow=0)}
    g=dict(do='gather')
    wait=dict(do='wait')
    move=dict(do='move',x=2,y=3)
    start={a.name:g,b.name:wait}
    def policy(n,f):
        if n==a.name and f['result'].startswith('Not done'): return [move,g]
        return [wait,wait]
    base,_=morning(w,start,lambda n,f:[wait,wait],0)
    for fee in (0,20,272,273):
        corrected,read=morning(w,start,policy,fee)
        assert corrected.people[a.name].has[E]-base.people[a.name].has[E]==272-fee
        assert read[b.name]['result']=='Waited.'
        assert corrected.rng.getstate()==base.rng.getstate()
    optimal,_=morning(w,{a.name:move,b.name:wait},lambda n,f:[g,g] if n==a.name else [wait,wait],0)
    assert optimal.people[a.name].has[E]-base.people[a.name].has[E]==552
    message={a.name:dict(do='say',recipient_name=b.name,text='hello'),b.name:wait}
    sent,seen=morning(w,message,policy,0)
    assert 'hello' not in str(seen[b.name]) and 'hello' in sent.view(b.name)
    try: morning(w,start,lambda n,f:[g]*3,0)
    except ValueError: pass
    else: raise AssertionError('four actions')
    assert w.day==1 and not w.log and a.has[E]==2500 and not b.mail
if __name__=='__main__': offline()
