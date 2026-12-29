"""One physical map. Reverse only the opening Places entries."""
import json,re
from crossing_pair import MODEL,SYSTEM,Sandbox,E,play,choose,phase,G,W
ARMS=('NN','RR','RN','NR')
TOP,CENTER,BOTTOM=(3,0),(5,3),(3,7)

def make(seed,training=False):
    w=Sandbox(seed,people=2,energy=900)
    a,b=w.people.values()
    a.at,b.at=(3,2),(3,5)
    sites=[(TOP,82),(CENTER,185),(BOTTOM,130)]
    if training:
        a.at=b.at=(6,3)
        sites=[((6,3),400)]
    w.sites={at:dict(what=E,left=n,flow=0,most=n,deep=0) for at,n in sites}
    w.audit()
    return w

def practice(ask):
    w=make(59951,True)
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

def swap(prompt):
    left,body=prompt.split('Places: ')
    line,right=body.split(r'\nBeings: ')
    assert line.endswith('.')
    first,second=line[:-1].split('; ')
    return left+'Places: '+second+'; '+first+r'.\nBeings: '+right

def run(label,seed,ask):
    w=make(seed)
    def present(k,p,s):
        return ask(k,swap(p) if label[int(k[-1])]=='R' else p,s)
    opening=play(w,present,label)
    harvest=play(w,ask,label+'H')
    return dict(opening=opening,harvest=harvest)

def offline():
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
        if len(k)>4:return dict(action=G)
        view=json.loads(p.split('\n',1)[1])['opening']
        at=tuple(map(int,re.search(r'Places: energy at (\d),(\d)',view).groups()))
        return dict(action=move(at))
    expected=[[TOP,CENTER],[CENTER,BOTTOM],[CENTER,CENTER],[TOP,BOTTOM]]
    ref=None
    for arm,targets in zip(ARMS,expected):
        row=run(arm,59953,first)
        assert row['opening']['positions']==targets
        assert row['opening']['close']==[784,784]
        def fixed(k,p,s):
            return dict(action=move(CENTER) if len(k)==4 else G)
        stable=run(arm,59953,fixed)
        if ref is None:ref=stable
        assert stable==ref
    for seat in range(2):
        key='2'+str(seat)
        for arm in ARMS:
            p=seen[arm+key]
            assert swap(swap(p))==p
            assert (swap(p) if arm[seat]=='R' else p)==seen['NN'+key]
if __name__=='__main__': offline()
