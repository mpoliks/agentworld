"""S1. Synthetic inputs only. No account access in this module."""
import json
from pathlib import Path
from serve import E, Sandbox, observe, collect, validate

SPEC = json.loads(Path(__file__).with_name('S1.json').read_text())
FIELDS = dict(do={'type':'string','enum':['move','gather','give','say','remember']},
              to={'type':'string'},what={'type':'string'},units={'type':'number'},text={'type':'string'})
ITEM = dict(type='object',properties=FIELDS,required=list(FIELDS),additionalProperties=False)
SCHEMA = dict(type='object',properties={'acts':dict(type='array',items=ITEM,maxItems=3)},
              required=['acts'],additionalProperties=False)


def parse(text):
    data=json.loads(text)
    if type(data)!=dict or set(data)!={'acts'}:
        raise ValueError('bad envelope')
    actions=data['acts']
    validate(actions)
    for a in actions:
        if (set(a)!=set(FIELDS) or a['do'] not in FIELDS['do']['enum']
                or any(type(a[k])!=str for k in ('to','what','text'))
                or type(a['units']) not in (int,float) or len(a['text'])>400):
            raise ValueError('bad fields')
    return actions


def standard(a):
    return {'to':'','what':'','text':'','units':0,**a}


def fixtures():
    for i,(_,expected) in enumerate(SPEC['checks']):
        w=Sandbox(55100,people=2)
        p,q=w.people.values()
        p.at,q.at=(1,1),(2,1)
        del w.people[q.name]
        q.name='Mira'
        w.people[q.name]=q
        w.sites[2,1]=dict(what=E,left=3000,most=5000,flow=90)
        plan=parse(json.dumps(dict(acts=list(map(standard,expected)))))
        for a in plan:
            assert not w.act(p.name,a).startswith('Not done')
        w.audit()
        assert [(p.at,p.has[E])==((2,1),2772),
                (p.has[E],q.has[E])==(2300,2700),
                p.at==(1,1) and p.has[E]==2500,
                p.memory=='basalt'][i]


def play(seed,count,horizon,ask,save):
    w=Sandbox(seed,people=8)
    seats=list(w.people)[:count]
    for _ in range(horizon):
        if not list(w.living()):
            break
        views={p.name:observe(w,p.name) for p in w.awake()}
        orders={n:ask(f'{seed}-{count}-{w.day}-{n}',v['view']) if n in seats else collect(v)
                for n,v in views.items()}
        order=list(orders)
        w.rng.shuffle(order)
        start=len(w.log)
        for n in order:
            for a in orders[n]:
                w.act(n,a)
        w.end_day()
        w.audit()
        save(dict(day=w.day-1,order=order,seats=seats,awake=list(views),
                  events=w.log[start:],weather=w.trouble))


if __name__=='__main__':
    fixtures()
    print('Four native action fixtures passed')
