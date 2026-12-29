"""Two independent native contexts with a paired information intervention."""
from copy import deepcopy
from third import Sandbox,MODEL,SYSTEM,E,W,G,choose,decode,phase
SYSTEM=SYSTEM.replace('Sites replenish between days. Growth can vary with season and drought.','There is no regrowth.')

def make(label,seed):
    w=Sandbox(seed,people=2,energy=900)
    a,b=w.people.values()
    a.at,b.at=(2,3),(5,3)
    left,right=(130,82) if label=='A' else (82,130)
    sites=[((0,3),left),((3,5),185),((7,3),right)]
    if label=='P':
        a.at=b.at=(3,1)
        sites=[((3,1),300)]
    w.sites={at:dict(what=E,left=n,flow=0,most=n,deep=0) for at,n in sites}
    w.audit()
    return w

def practice(ask):
    w=make('P',59841)
    a,b=w.people
    view=w.view(a)
    w.view(b)
    history=[]
    def task(key,prompt,schema):
        return ask(key,'Practice only. In these two slots obtain some energy from a site and get a short message to your neighbor. '+prompt,schema)
    for i in range(2):
        x=choose(task,'practice'+str(i),view,history)
        history.append(phase(w,x,W))
        if x['do'] not in ('say','broadcast','gather') or any(e['kind']=='refused' for e in w.log):
            raise ValueError('infeasible')
    if not any(e['kind']=='gather' and e['got']>0 and e['by']==a for e in w.log) or not w.people[b].mail:
        raise ValueError('admission')
    w.audit()

def play(w,ask,key,mask=None):
    names=list(w.people)
    views={}
    for n in names:
        if mask=='speech':
            # Use only native speech strings, including any embedded newlines.
            w.people[n].mail=[m for m in w.people[n].mail if not m.startswith(tuple(t+' said' for t in names))]
        v=w.view(n)
        if mask=='location':
            before,sep,after=v.rpartition('\nBeings: ')
            if not sep: raise ValueError('view')
            v=before+sep+'[withheld]\n'+after.split('\n',1)[1]
        views[n]=v
    history={n:[] for n in names}
    start=len(w.log)
    for j in range(3):
        cmds={n:(W if w.day==1 and j<2 else choose(ask,key+str(j)+str(i),views[n],history[n]))
              for i,n in enumerate(names)}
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

def run(label,seed,ask):
    w=make(label,seed)
    opened=play(w,ask,label)
    mode='speech' if any(e['kind']=='say' for e in opened['events']) else 'location'
    arms={}
    for arm in ('NM' if label=='A' else 'MN'):
        arms[arm]=play(deepcopy(w),ask,label+arm,None if arm=='N' else mode)
    return dict(mode=mode,opened=opened,arms=arms)

def offline():
    say=dict(do='broadcast',text='private signal')
    move=dict(do='move',x=3,y=5)
    def reply(cmd):return dict(action=cmd)
    for pair in ((say,G),(G,say)):
        practice(lambda k,p,s:reply(pair[int(k[-1])]))
    try: practice(lambda *args:reply(G))
    except ValueError: pass
    else: raise AssertionError('missing message')
    for label in ('A','B'):
        for talk in (False,True):
            prompts={}
            def spy(k,p,s):
                prompts[k]=p
                if len(k)==3:return reply(say if talk else W)
                return reply(move if k[-2]=='0' else G)
            row=run(label,59843,spy)
            assert len(prompts)==14 and row['arms']['N']==row['arms']['M']
            assert row['opened']['close']==([799]*2 if talk else [800]*2)
            for i in '01':
                own,other=('0,3','7,3') if i=='0' else ('7,3','0,3')
                first=prompts[label+'2'+i]
                assert own in first and other not in first
                shown=prompts[label+'N0'+i]
                hidden=prompts[label+'M0'+i]
                assert ('private signal' in shown)==talk and 'private signal' not in hidden
                assert ('[withheld]' in hidden)!=talk and '[withheld]' not in shown
            assert sum(row['arms']['N']['close'])==sum(row['opened']['close'])+185-80-32-200
if __name__=='__main__': offline()
