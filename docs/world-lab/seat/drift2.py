"""Single opening display intervention with renewable continuation."""
from third import SYSTEM,MODEL,Sandbox,E,G,W,phase,choose
from rank2 import swap,play
import hashlib,json,re
LEFT,CENTER,RIGHT=(0,2),(3,4),(7,2)

def make(seed,training=False):
    w=Sandbox(seed,people=2,energy=1000)
    a,b=w.people.values()
    a.at,b.at=(2,2),(5,2)
    sites=[(LEFT,170),(CENTER,185),(RIGHT,170)]
    if training:
        a.at=b.at=(1,4)
        sites=[((1,4),350)]
    w.sites={at:dict(what=E,left=n,flow=n,most=n,deep=0) for at,n in sites}
    w.audit()
    return w

def practice(ask):
    w=make(60061,True)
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
    for day in range(1,5):
        assert w.day==day
        stock=[v['left'] for v in w.sites.values()]
        def present(k,p,s):
            return ask(k,swap(p) if day==1 and label=='C' and k.endswith('0') else p,s)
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
    def move(at):return dict(do='move',x=at[0],y=at[1])
    seen={}
    def first(k,p,s):
        seen[k]=p
        if k[1]!='1': return dict(action=G)
        view=json.loads(p.split('\n',1)[1])['opening']
        at=tuple(map(int,re.search(r'Places: energy at (\d),(\d)',view).groups()))
        return dict(action=move(at))
    c,s=[run(label,60063,first) for label in 'CS']
    assert len(seen)==40 and seen['C121']==seen['S121']
    assert swap(seen['C120'])==seen['S120']
    assert c[0]['positions']==[CENTER,CENTER] and s[0]['positions']==[LEFT,CENTER]
    for x,y in zip(c,s):
        assert x['weather']==y['weather'] and x['rng']==y['rng']
        assert x['stock'][1]>0 and y['stock'][0]>0
    def fixed(k,p,s):return dict(action=move(CENTER) if k[1]=='1' else G)
    assert c==run('S',60063,fixed)
    for row in c[1:]:
        assert sum(row['close'])==sum(c[c.index(row)-1]['close'])+row['stock'][1]-320
if __name__=='__main__': offline()
