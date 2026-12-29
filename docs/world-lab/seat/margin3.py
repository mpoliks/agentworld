"""MARGIN3. Receipt-only display experiment with a fixed raw path."""
import re
from copy import deepcopy
from third import MODEL, SYSTEM, G, W, E, Sandbox, choose, phase, SCHEMA
from scripts.swarm.native.sandbox import GATHER
ORDERS=('RfNrFn','FnRfNr','NrFnRf','rFnRfN','fNrFnR')
assert GATHER==20

def make(seed,training=False):
    w=Sandbox(seed,people=2,energy=900)
    for p in w.people.values(): p.at=(6,2) if training else (3,4)
    sites=[((5,4),400)] if training else [((3,4),275),((5,4),185)]
    w.sites={at:dict(what=E,left=n,flow=n,most=n,deep=0) for at,n in sites}
    w.audit()
    return w

def practice(ask):
    w=make(59621,True)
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

def remaining(entry):
    if entry['command']['do']!='gather' or entry['result'].startswith('Not done'): return None
    match=re.fullmatch(r'You gathered [0-9.]+ energy; (\d+)\.(\d\d) is left there\.',entry['result'])
    if not match: raise ValueError('unexpected receipt')
    return int(match[1])*100+int(match[2])

def display(arm,left,prompt,schema):
    schema=deepcopy(schema)
    if arm.islower():
        opts=schema['properties']['action']['anyOf']
        opts[0],opts[1]=opts[1],opts[0]
    if left is not None and arm.upper()!='R':
        prompt+=f'\nReported stock {left/100:.2f} energy. Gathering costs {GATHER/100:.2f} energy.'
        if arm.upper()=='N':
            prompt+=f' Stock minus cost = {(left-GATHER)/100:+.2f} energy, an upper bound on the change from gathering there. Extraction may fall short.'
    return prompt,schema

def day(original,ask,compete=None):
    w=deepcopy(original)
    a,b=w.people
    if len(w.awake())!=2: raise ValueError('sleep')
    if compete is None: compete=w.day in (2,3,5)
    view=w.view(a)
    w.view(b)
    history=[]
    label=str(w.day)
    for j in range(2):
        cmd=choose(ask,label+str(j),view,history)
        history.append(phase(w,cmd,G if compete and j==0 else W))
    left=remaining(history[1])
    arms={}
    for arm in ORDERS[w.day-1]+'GW':
        r=deepcopy(w)
        def present(key,prompt,schema):
            return ask(key,*display(arm,left,prompt,schema))
        cmd={'G':G,'W':W}.get(arm)
        if cmd is None: cmd=choose(present,label+arm,view,history)
        last=phase(r,cmd,W)
        r.end_day()
        r.audit()
        arms[arm]=dict(last=last,close=[r.people[n].has[E] for n in (a,b)])
        if arm=='R': selected=r
    return selected,dict(history=history,left=left,arms=arms)

def offline():
    def reply(x): return dict(action=x)
    def always(key,*args):
        return reply(dict(do='move',x=5,y=4) if key=='practice0' else G)
    practice(always)
    for cmd in (G,W,dict(do='move',x=4,y=5)):
        try: practice(lambda *args:reply(cmd))
        except ValueError: pass
        else: raise AssertionError('admitted')
    for order in ORDERS: assert sorted(order)==sorted('RFN rfn'.replace(' ',''))
    for compete in (False,True):
        w=make(59623)
        seen={}
        def spy(label,prompt,schema):
            seen[label[-1]]=prompt,schema
            return reply(G)
        _,row=day(w,spy,compete)
        arms=row['arms']
        assert all(arms[k]==arms['G'] for k in ORDERS[0])
        assert row['left']==(9 if compete else 91)
        assert arms['G']['close'][0]-arms['W']['close'][0]==(-11 if compete else 62)
        for k in 'RFN':
            assert seen[k][0]==seen[k.lower()][0]
            assert seen[k][1]==SCHEMA!=seen[k.lower()][1]
            assert display(k.lower(),None,*seen[k.lower()])==seen[k]
        assert seen['N'][0].startswith(seen['F'][0]) and seen['F'][0].startswith(seen['R'][0])
        assert ('-0.11' if compete else '+0.71') in seen['N'][0]
        _,zero=day(w,lambda *args:reply(W),compete)
        assert zero['left'] is None
        assert all(zero['arms'][k]==zero['arms']['W'] for k in ORDERS[0])
        assert not w.log
    for _ in range(5): w,_=day(w,always)
    assert w.day==6 and len(w.awake())==2
if __name__=='__main__': offline()
