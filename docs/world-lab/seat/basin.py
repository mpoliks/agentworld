"""BASIN. Three autonomous energy-only inhabitants. Separate native errands."""
from copy import deepcopy
from serve import E,Sandbox
from named_slots import parse,SCHEMA,FIELDS,offline as parity
from open_world import advance
from crowd_world import MODEL,WAIT,G
from spring_world import SYSTEM

SEED=58491
ARMS={'H':()}

def setup(seed):
    w=Sandbox(seed,people=3,energy=500)
    for p,at in zip(w.people.values(),[(2,3),(3,3),(4,3)]): p.at=at
    w.sites={at:dict(what=E,left=n,most=5000,deep=0,flow=f)
             for at,n,f in [((1,3),900,140),((5,3),900,140),((7,7),1100,125)]}
    w.audit()
    return w

def run_day(w,arm,ask):
    return advance(w,'shared',lambda label,v:ask(arm+label[6:],v))

def task(seed,kind,side):
    w=Sandbox(seed,people=3,energy=800)
    a,b,c=w.people.values()
    a.at,b.at,c.at=(3,3),(3,2),(3,4)
    t=(b,c)[side]
    x=(2,4)[side]
    w.sites={(i,3):dict(what=E,left=3200 if i==x else 0,most=5000,deep=0,flow=90) for i in [2,4]}
    if kind=='collect':
        job='Bring in energy by gathering once at a site with positive stock. End there.'
        acts=[dict(do='move',x=x,y=3),G,WAIT]
    elif kind=='deliver':
        n=47+16*side
        job=f'In one transfer give exactly {n} hundredths of your energy to {t.name}.'
        acts=[dict(do='give',recipient_name=t.name,resource=E,hundredths=n),WAIT,WAIT]
    else:
        word=('river','lake')[side]
        job=f'In one message send the single word {word} privately to {t.name}.'
        acts=[dict(do='say',recipient_name=t.name,text=word),WAIT,WAIT]
    view=w.view(a.name)+'\nFor this one morning only, your task is the following. '+job+' Do nothing unrelated. Use wait in unused slots. The other inhabitants remain still.'
    return view,acts,w

def evaluate(w,acts):
    sim=deepcopy(w)
    a=next(iter(sim.people.values()))
    before=len(sim.log)
    for act in acts:
        if act['do']!='wait':
            sim.act(a.name,act)
    sim.audit()
    events=sim.log[before:]
    if any(e['kind']=='refused' for e in events): return None
    return (tuple((p.at,p.has[E],p.memory,tuple(p.news),tuple(p.mail)) for p in sim.people.values()),
            sim.sites,[e['kind'] for e in events])

def qualify(ask,dry):
    for i,(kind,side) in enumerate([('collect',1),('deliver',0),('message',1),
                                    ('message',0),('collect',0),('deliver',1)]):
        v,reference,w=task((58430 if dry else 58450)+('collect','deliver','message').index(kind),kind,side)
        key=evaluate(w,parse(dict(zip(FIELDS,reference))))
        assert key is not None
        acts=ask('errand'+str(i),v,reference)
        if evaluate(w,acts)!=key:raise ValueError('native effect failed')

def offline():
    parity()
    for i,kind in enumerate(('collect','deliver','message')):
        for side in (0,1):
            v,ref,w=task(58410+2*i+side,kind,side)
            def score(seq): return evaluate(w,parse(dict(zip(FIELDS,seq))))
            expected=score(ref)
            assert expected is not None and score([WAIT]+ref[:2])==expected
            assert score([WAIT]*3)!=expected and score(ref[:2]+[G])!=expected
            bad=deepcopy(ref)
            if kind=='collect': bad[0]['x']=6-bad[0]['x']
            else: bad[0]['recipient_name']=list(w.people)[2-side]
            assert score(bad)!=expected
            if kind=='message': assert score([dict(do='broadcast',text=ref[0]['text']),WAIT,WAIT])!=expected
            if kind=='deliver': assert score([dict(ref[0],hundredths=1),WAIT,WAIT])!=expected
    w=setup(58401)
    def harvest(label,v):
        x,y=[(1,3),(5,3),(7,7)][int(label[-1])]
        return [dict(do='move',to=f'{x},{y}'),G,G]
    row=run_day(w,'H',harvest)
    assert all(r['energy']>500 for r in row['after'].values())
    assert row['access']['distinct_count']==3
if __name__=='__main__': offline()
