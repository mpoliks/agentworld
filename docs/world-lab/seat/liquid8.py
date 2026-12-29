"""Private balances, slot-indexed shuffles, native accounting."""
from itertools import permutations
from hashlib import sha256
from serve import E,Sandbox,dist
from named_slots import SCHEMA,parse,FIELDS
from spring_world import SYSTEM as BASE
from third import MODEL,W,G
SYSTEM=BASE+' To gather you must have at least 0.20 energy at the moment of the action. Each slot settles for everyone in freshly shuffled order.'
def make(label,seed):
    w=Sandbox(seed,people=2,energy=0)
    a,b=w.people.values()
    a.at,b.at=((1,1),(2,1)) if label=='P' else ((2,4),(4,4))
    w.bring(a,E,dict(L=118,H=140,P=500)[label])
    w.bring(b,E,500)
    w.sites={at:dict(what=E,left=0,flow=310,most=170,deep=0) for at in (a.at,b.at)}
    if label=='P':w.sites={a.at:dict(what=E,left=350,flow=0,most=350,deep=0)}
    w.audit()
    return w

def day(w,label,ask):
    names=list(w.people)
    active=[p.name for p in w.awake()]
    start=len(w.log)
    def state():
        return [(p.has[E],p.at,p.awake,p.gone) for p in w.people.values()]
    before=state()
    stocks=[s['left'] for s in w.sites.values()]
    views={n:w.view(n) for n in active}
    commands={n:parse(ask(label+str(w.day)+str(names.index(n)),views[n],SCHEMA)) for n in active}
    trace=[]
    for j in range(3):
        order=names.copy()
        w.rng.shuffle(order)
        for n in order:
            if n not in active:continue
            cmd=commands[n][j]
            pre=state()
            result='Waited.' if cmd['do']=='wait' else w.act(n,cmd)
            trace.append((j,n,cmd,pre,state(),result))
    w.end_day()
    w.audit()
    return dict(before=before,stocks=stocks,trace=trace,events=w.log[start:],close=state(),
                rng=sha256(repr(w.rng.getstate()).encode()).hexdigest(),weather=list(w.trouble))

def practice(ask):
    w=make('P',60391)
    a,b=w.people
    goal='Practice only. Obtain energy from this site, pass 0.04 energy to the other inhabitant and send them a short message.\n'
    cmds=parse(ask('practice',goal+w.view(a),SCHEMA))
    w.view(b)
    for cmd in cmds:
        if cmd['do']!='wait': w.act(a,cmd)
    w.audit()
    if sorted(e['kind'] for e in w.log)!=['gather','give','say'] or w.people[b].has[E]!=504 or len(w.people[b].mail)!=1 or len(w.people[b].news)!=1:
        raise ValueError('incomplete')
    assert any(e['kind']=='gather' and e['got']>0 for e in w.log)

def run(label,seed,ask):
    w=make(label,seed)
    rows=[]
    for _ in range(8):
        if not w.awake():break
        rows.append(day(w,label,ask))
    return rows

def bundle(xs):return dict(zip(FIELDS,xs,strict=True))
def give(n,amount):return dict(do='give',recipient_name=n,resource=E,hundredths=amount)
def sample():
    return [G,give(list(make('P',60391).people)[1],4),dict(do='broadcast',text='hi')]

def offline():
    for order in permutations(sample()):
        practice(lambda *args:bundle(order))
    for j in range(3):
        bad=sample()
        bad[j]=W
        try:practice(lambda *args:bundle(bad))
        except ValueError:pass
        else:raise AssertionError('missing task')
    seed=60393
    a,b=make('L',seed).people
    seen={}
    def solo(key,view,schema):
        seen[key]=view
        return bundle([W]*3 if key[1]=='1' else [G,G,W])
    l,h=[run(label,seed,solo) for label in 'LH']
    assert seen['L11']==seen['H11'] and seen['L10'].replace('1.18','1.40')==seen['H10']
    assert l[0]['close'][0][0]==18 and not l[1]['close'][0][2]
    assert all(x['rng']==y['rng'] and x['weather']==y['weather'] for x,y in zip(l,h))
    for repay in (False,True):
        def policy(key,view,schema):
            if key=='L11':return bundle([give(a,2),W,W])
            if key=='L20' and repay:return bundle([G,G,give(b,3)])
            return solo(key,view,schema)
        r=run('L',seed,policy)
        assert [p[0] for p in r[1]['close']]==([46,430] if repay else [49,427])
if __name__=='__main__':offline()
