"""Follow all four branches into tomorrow, independent of choices."""
from copy import deepcopy
from margin3 import MODEL,SYSTEM,Sandbox,E,choose,phase,remaining,G,W,display,SCHEMA

ORDER={'T':'FSXC','R':'CXSF'}
MOVE=dict(do='move',x=6,y=2)

def make(label,seed):
    w=Sandbox(seed,people=2,energy=900)
    for p in w.people.values(): p.at=(2,6) if label=='P' else (4,2)
    dest=185 if label=='T' else 310
    sites=[((4,5),400,400)] if label=='P' else [((4,2),275,28),((6,2),dest,dest)]
    w.sites={at:dict(what=E,left=n,flow=f,most=n,deep=0) for at,n,f in sites}
    w.audit()
    return w

def practice(ask):
    w=make('P',59731)
    a,b=w.people
    view=w.view(a)
    w.view(b)
    history=[]
    for i in range(2):
        x=choose(ask,'practice'+str(i),view,history,True)
        history.append(phase(w,x,W))
        if w.people[a].at not in w.sites or any(e['kind']=='refused' for e in w.log):
            raise ValueError('unreachable')
    if not any(e['kind']=='gather' and e['got']>0 and e['by']==a for e in w.log):
        raise ValueError('no harvest')
    w.audit()

def present(label,arm,left,prompt,schema):
    if label=='R': _,schema=display('r',None,prompt,schema)
    if left is not None:
        prompt+=f'\nReported stock {left/100:.2f} energy. Gathering costs 0.20 energy.'
        if arm in ('S','X'):prompt+=f' Stock minus cost = {(left-20)/100:+.2f} energy.'
        if arm in ('C','X'):prompt+=' Stock minus cost is an upper bound on the change from gathering there. Extraction may fall short.'
    return prompt,schema

def run(label,seed,ask):
    w=make(label,seed)
    a,b=w.people
    def order(key,view,history,arm=None,left=None):
        def send(name,prompt,schema):
            return ask(name,*present(label,arm,left,prompt,schema))
        return choose(send,label+key,view,history)
    def end(r,history):
        r.end_day()
        r.audit()
        if len(r.awake())!=2: raise ValueError('sleep')
        return dict(actions=history,at=r.people[a].at,close=[r.people[n].has[E] for n in (a,b)],
                    stocks=[v['left'] for v in r.sites.values()])
    view=w.view(a)
    w.view(b)
    prefix=[]
    for j in range(2):
        prefix.append(phase(w,order(str(j),view,prefix),G if j==0 else W))
    left=remaining(prefix[1])
    forks={}
    rows={}
    for arm in ORDER[label]:
        r=deepcopy(w)
        cmd=order(arm,view,prefix,arm,left)
        rows[arm]=[end(r,prefix+[phase(r,cmd,W)])]
        forks[arm]=r
    for arm in reversed(ORDER[label]):
        r=forks[arm]
        view=r.view(a)
        r.view(b)
        history=[]
        for j in range(3):
            history.append(phase(r,order(arm+str(j),view,history),W))
        rows[arm].append(end(r,history))
    return rows

def offline():
    def reply(cmd):return dict(action=cmd)
    practice(lambda k,p,s:reply(dict(do='move',x=4,y=5) if k=='practice0' else G))
    try: practice(lambda *args:reply(G))
    except ValueError: pass
    else: raise AssertionError('admitted')
    for label in ORDER:
        seen={}
        def spy(key,prompt,schema):
            seen[key]=prompt,schema
            return reply(G)
        rows=run(label,59733,spy)
        assert len(seen)==18 and all(row==rows['F'] for row in rows.values())
        for arm in ORDER[label]:
            prompt,schema=seen[label+arm]
            assert (schema==SCHEMA)==(label=='T')
            assert ('-0.11' in prompt)==(arm in 'SX')
            assert ('upper bound' in prompt)==(arm in 'CX')
            assert 'Reported stock 0.09' in prompt
            for j in range(3): assert seen[label+arm+str(j)]==seen[label+'F'+str(j)]
        def control(key,prompt,schema):
            if len(key)==2 and key[1].isalpha():return reply(MOVE if key[1] in 'SX' else W)
            if len(key)==3:
                if key[1] in 'FC' and key[-1]=='0':return reply(MOVE)
                if key[1] in 'SX' and label=='T' and key[-1]=='2':return reply(W)
            return reply(G)
        rows=run(label,59733,control)
        assert rows['S'][1]['close'][0]-rows['F'][1]['close'][0]==(0 if label=='T' else 64)
        assert rows['S']==rows['X'] and rows['F']==rows['C']
if __name__=='__main__': offline()
