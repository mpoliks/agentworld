"""Matched renewal after opening depletion. No presentation changes."""
from occupied import play,SYSTEM,MODEL,Sandbox,E,G,W,phase,choose
import hashlib
LEFT,CENTER=(5,3),(3,3)

def make(seed,training=False):
    w=Sandbox(seed,people=2,energy=1000)
    a,b=w.people.values()
    a.at,b.at=CENTER,CENTER
    sites=[(CENTER,185),(LEFT,170)]
    if training:
        a.at=b.at=(4,6)
        sites=[((4,6),340)]
    w.sites={at:dict(what=E,left=n,flow=n,most=n,deep=0) for at,n in sites}
    w.audit()
    return w

def practice(ask):
    w=make(60281,True)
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
    if label=='D': w.sites[CENTER]['left']=0
    rows=[]
    for day in range(1,4):
        assert w.day==day
        stock=[v['left'] for v in w.sites.values()]
        row=play(w,ask,label+str(day))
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
    f,d=[run(label,60283,constant) for label in 'FD']
    assert len(seen)==36
    for i in '01':
        assert seen['F10'+i].replace('1.85 there','0.00 there')==seen['D10'+i]
    assert sum(f[0]['close'])-sum(d[0]['close'])==185
    for x,y in zip(f,d):
        assert x['weather']==y['weather'] and x['rng']==y['rng']
    def leave(k,p,s):
        return dict(action=dict(do='move',x=5,y=3) if k[1:]=='100' else G)
    def respond(k,p,s):
        if '0.00 there' in p:return leave(k,p,s)
        return constant(k,p,s)
    assert run('F',60283,respond)==f
    for label,stay in zip('FD',(f,d)):
        split=run(label,60283,leave)
        if label=='D':assert run(label,60283,respond)==split
        assert split[0]['positions']==[LEFT,CENTER]
        after=split[0]['close'][1]
        assert after==(1025 if label=='F' else 840)
        if __name__=='__main__':print(label,stay[0]['close'],split[0]['close'])
if __name__=='__main__': offline()
