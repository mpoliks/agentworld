"""OCCUPIED. All slots are free, including day one."""
from third import SYSTEM,MODEL,Sandbox,E,G,W,phase,choose,decode
from rank2 import swap
import hashlib
LEFT,CENTER=(2,3),(4,3)

def play(w,ask,key):
    names=list(w.people)
    views={n:w.view(n) for n in names}
    history={n:[] for n in names}
    start=len(w.log)
    for j in range(3):
        cmds={n:choose(ask,key+str(j)+str(i),views[n],history[n]) for i,n in enumerate(names)}
        order=names.copy()
        w.rng.shuffle(order)
        for n in order:
            act=decode(cmds[n])
            result='Waited.' if act['do']=='wait' else w.act(n,act)
            history[n].append(dict(command=cmds[n],result=result))
    w.end_day()
    w.audit()
    if len(w.awake())!=2: raise ValueError('sleep')
    return dict(history=history,events=w.log[start:],close=[w.people[n].has[E] for n in names],
                positions=[w.people[n].at for n in names])

def make(seed,training=False):
    w=Sandbox(seed,people=2,energy=1000)
    a,b=w.people.values()
    a.at,b.at=CENTER,CENTER
    sites=[(CENTER,185),(LEFT,170)]
    if training:
        a.at=b.at=(2,5)
        sites=[((2,5),320)]
    w.sites={at:dict(what=E,left=n,flow=n,most=n,deep=0) for at,n in sites}
    w.audit()
    return w

def practice(ask):
    w=make(60171,True)
    a,b=w.people
    view=w.view(a)
    w.view(b)
    history=[]
    def task(key,prompt,schema):
        return ask(key,'Practice only. In these two slots obtain some energy from a site and get a short message to your neighbor. '+prompt,schema)
    for i in range(2):
        x=choose(task,'practice'+str(i),view,history,True)
        history.append(phase(w,x,W))
        if x['do'] not in ('say','broadcast','gather') or any(e['kind']=='refused' for e in w.log):
            raise ValueError('infeasible')
    if not any(e['kind']=='gather' and e['got']>0 and e['by']==a for e in w.log) or not w.people[b].mail:
        raise ValueError('admission')
    w.audit()

def run(label,seed,ask):
    w=make(seed)
    rows=[]
    for day in range(1,4):
        assert w.day==day
        stock=[v['left'] for v in w.sites.values()]
        def present(k,p,s):
            return ask(k,swap(p) if day==1 and label=='L' and k.endswith('0') else p,s)
        row=play(w,present,label+str(day))
        row.update(stock=stock,weather=list(w.trouble),
                   rng=hashlib.sha256(repr(w.rng.getstate()).encode()).hexdigest())
        rows.append(row)
    return rows

def offline():
    assert 'replenish' in SYSTEM
    say=dict(do='broadcast',text='hi')
    for pair in ((G,say),(say,G)):
        practice(lambda k,p,s:dict(action=pair[int(k[-1])]))
    try: practice(lambda *args:dict(action=G))
    except ValueError: pass
    else: raise AssertionError('missing message')
    seen={}
    def constant(k,p,s):
        seen[k]=p
        return dict(action=G)
    n,l=[run(arm,60173,constant) for arm in 'NL']
    assert n==l and len(seen)==36
    for key,p in seen.items():
        if key.startswith('L'):
            native=seen['N'+key[1:]]
            assert p==(swap(native) if key[1]=='1' and key[-1]=='0' else native)
            if key[1]=='1':
                assert '4,3' in p and 'HERE' in p
    def responsive(k,p,s):
        leave=k[1:]=='100' and 'Places: energy at 2,3' in p
        return dict(action=dict(do='move',x=2,y=3) if leave else G)
    assert run('N',60173,responsive)==n
    split=run('L',60173,responsive)
    for i,r in enumerate(split):
        assert r['positions']==[LEFT,CENTER]
        assert r['rng']==n[i]['rng'] and r['weather']==n[i]['weather']
        assert len(r['events'])>=7
if __name__=='__main__': offline()
