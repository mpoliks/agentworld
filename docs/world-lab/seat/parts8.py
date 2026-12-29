"""Private material stocks, two mobile producers, no executable designs."""
from copy import deepcopy
from itertools import permutations
from hashlib import sha256
from third import MODEL,W,G,E
from crowd_world import SYSTEM as BASE
from make_action import Productive,RECIPE,validate
from named_slots import OPTIONS,record,variant,FIELDS,decode

opts=deepcopy(OPTIONS)
next(v for v in opts if 'resource' in v['properties'])['properties']['resource']['enum']=[E,'metal','stone','kit']
opts.append(variant('make_kit',hundredths=dict(type='integer',minimum=1,maximum=2000)))
SCHEMA=record(**{k:dict(anyOf=opts) for k in FIELDS})
MAKE=dict(do='make_kit',hundredths=150)

def system(arm):
    power='25 percent higher before rounding and stock limits, up to 3.75 energy' if arm!='I' else 'unchanged, up to 3 energy'
    return BASE.replace('resource energy','resource energy, metal, stone or kit').replace('for up to 3 units','for up to 3 units without kit')+(
        ' Other inventories are private. The additional command make_kit uses integer hundredths of kit. '
        'Each 100 hundredths consumes 1.00 metal and 2.00 stone proportionally. Each batch costs 0.40 energy. '
        'Missing inputs prevent making. Holding at least 1.00 kit automatically makes energy yield '+power+
        '. Each eligible energy gather wears away 0.02 kit. Kit does not affect material gathering. '
        'Orders settle one slot at a time with fresh shuffle per slot.')

def parse(obj):
    if type(obj)!=dict or set(obj)!=set(FIELDS):raise ValueError('slots')
    acts=[]
    for k in FIELDS:
        x=obj[k]
        if x.get('do')=='make_kit':
            v=x['hundredths']
            if set(x)!={'do','hundredths'} or type(v)!=int or not 1<=v<=2000:raise ValueError('amount')
            a=dict(RECIPE,units=v/100)
        elif x.get('do')=='give':
            if x['resource'] not in (E,'metal','stone','kit'):raise ValueError('resource')
            a=dict(decode(dict(x,resource=E)),what=x['resource'])
        else:a=decode(x)
        acts.append(a)
    validate(acts)
    return acts

def make(arm,seed):
    w=Productive(seed,people=2,effective=arm!='I',floor=True)
    a,b=w.people.values()
    a.at,b.at=(3,3),(5,3)
    w.sites={at:dict(what=k,left=n,flow=0,most=n,deep=0)
             for at,k,n in [(a.at,E,12000),(b.at,E,12000),((3,4),'stone',4500),((5,4),'metal',4500)]}
    if arm=='P':
        w.bring(a,'metal',200)
        w.bring(a,'stone',400)
    else:
        w.bring(a,'metal',300)
        w.bring(b,'stone',600)
    w.audit()
    return w

def give(n,t,v):return dict(do='give',recipient_name=n,resource=t,hundredths=v)
def bundle(xs):return dict(zip(FIELDS,xs,strict=True))
def sample():
    return [MAKE,give(list(make('P',60571).people)[1],'metal',50),G]

def practice(ask):
    w=make('P',60571)
    a,b=w.people
    goal='Practice only. Make 1.50 kit, pass 0.50 metal to your neighbor and use the kit to gather in this bundle.\n'
    acts=parse(ask('practice',goal+w.view(a),SCHEMA))
    for x in acts:w.act(a,x)
    w.audit()
    if (w.people[a].has['kit']!=148 or w.people[b].has['metal']!=50 or
        not any(e['kind']=='gather' and e['got']==375 for e in w.log)):
        raise ValueError('admission')

def run(arm,seed,ask):
    w=make(arm,seed)
    names=list(w.people)
    rows=[]
    for d in range(1,9):
        start=len(w.log)
        acts={n:parse(ask(arm+str(d)+str(i),w.view(n),SCHEMA)) for i,n in enumerate(names)}
        results=[]
        for j in range(3):
            order=names.copy()
            w.rng.shuffle(order)
            for n in order:
                x=acts[n][j]
                results.append((n,x,w.act(n,x)))
        w.end_day()
        w.audit()
        if len(w.awake())!=2:raise ValueError('sleep')
        rows.append(dict(events=w.log[start:],results=results,held=[dict(p.has) for p in w.people.values()],
                         wear=w.used['kit'],rng=sha256(repr(w.rng.getstate()).encode()).hexdigest()))
    return rows

def offline():
    assert 'no regrowth' in system('E') and 'metal, stone or kit' in system('E')
    for xs in permutations(sample()):
        try:practice(lambda *args:bundle(xs))
        except ValueError:assert xs.index(G)<xs.index(MAKE)
        else:assert xs.index(G)>xs.index(MAKE)
    a,b=make('E',60573).people
    rng=None
    for arm in 'EI':
        for mode in ('swap','solo','plain'):
            def ask(k,p,s):
                i=int(k[-1])
                plan=[G]*24
                if mode=='swap':plan[:2]=[give(a,'stone',300) if i else give(b,'metal',150),MAKE]
                if mode=='solo':plan[:4]=[dict(do='move',x=3+2*i,y=4),G,dict(do='move',x=3+2*i,y=3),MAKE]
                j=3*(int(k[1])-1)
                return bundle(plan[j:j+3])
            rows=run(arm,60573,ask)
            assert all(e['kind']!='refused' for r in rows for e in r['events'])
            assert rng in (None,rows[-1]['rng'])
            rng=rows[-1]['rng']
            expected={'plain':8420,'swap':9470 if arm=='E' else 7820,'solo':8724 if arm=='E' else 7224}[mode]
            assert [p[E] for p in rows[-1]['held']]==[expected]*2,rows[-1]['held']
            assert rows[-1]['wear']=={'plain':0,'swap':88,'solo':80}[mode]
if __name__=='__main__':offline()
