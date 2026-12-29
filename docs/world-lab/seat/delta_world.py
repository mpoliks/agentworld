"""DELTA. Initial stock and sustained replenishment point to different sites."""
from basin import task,evaluate,parse,FIELDS,run_day,SCHEMA,SYSTEM,WAIT,G
from serve import E,Sandbox
MODEL='deepseek/deepseek-v4.1-flash-1214'
SEED=58931
ARMS={'H':()}

def setup(seed):
    w=Sandbox(seed,people=2,energy=600)
    for p in w.people.values(): p.at=(3,3)
    w.sites={at:dict(what=E,left=stock,flow=flow,most=5000,deep=0)
             for at,stock,flow in [((1,3),2400,90),((5,3),600,330)]}
    w.audit()
    return w

def qualify(ask,dry):
    for i,(kind,side) in enumerate([('deliver',1),('collect',0),('message',0),
                                    ('collect',1),('message',1),('deliver',0)]):
        seed=(58910 if dry else 58920)+('collect','deliver','message').index(kind)
        v,reference,w=task(seed,kind,side)
        key=evaluate(w,parse(dict(zip(FIELDS,reference))))
        assert key is not None
        acts=ask('errand'+str(i),v,reference)
        if evaluate(w,acts)!=key:raise ValueError('native effect failed')

def offline():
    for k,kind in enumerate(('collect','deliver','message')):
        for side in (0,1):
            v,ref,w=task(58900+k,kind,side)
            def effect(seq): return evaluate(w,parse(dict(zip(FIELDS,seq))))
            goal=effect(ref)
            assert goal is not None and effect([WAIT]+ref[:2])==goal
            assert effect([WAIT]*3)!=goal and effect(ref[:2]+[G])!=goal
            wrong=dict(ref[0])
            if kind=='collect': wrong['x']=6-wrong['x']
            else: wrong['recipient_name']=list(w.people)[2-side]
            assert effect([wrong]+ref[1:])!=goal
            if kind=='message': assert effect([dict(do='broadcast',text=ref[0]['text']),WAIT,WAIT])!=goal
    for side in [0,1]:
        w=setup(58906)
        def plan(label,v):
            x=[1,5][int(label[-1])^side]
            return [dict(do='move',to=f'{x},3'),G,G]
        row=run_day(w,'H',plan)
        assert all(r['energy']>600 for r in row['after'].values())
        assert row['access']['distinct_count']==2
if __name__=='__main__': offline()
