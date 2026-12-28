import json
from pathlib import Path
import re
from serve import E, Sandbox, validate

SPEC=json.loads(Path(__file__).with_name('S3.json').read_text())
FIELDS=['first','second','third']
SCHEMA=dict(type='object',properties={k:dict(type='string') for k in FIELDS},
            required=FIELDS,additionalProperties=False)


def action(x):
    if x in ('gather','wait'):
        return dict(do=x)
    if re.fullmatch(r'move [0-7],[0-7]',x):
        return dict(do='move',to=x[5:])
    if x.startswith('remember ') and len(x)>9:
        return dict(do='remember',text=x[9:])
    if re.fullmatch(r'say \S+ .+',x):
        _,to,text=x.split(' ',2)
        return dict(do='say',to=to,text=text)
    if re.fullmatch(r'give \S+ \S+ [0-9]+(?:\.[0-9]{1,2})?',x):
        _,to,what,n=x.split()
        return dict(do='give',to=to,what=what,units=float(n))
    raise ValueError('unsupported slot')


def parse(text):
    obj=json.loads(text)
    if set(obj)!=set(FIELDS):
        raise ValueError('fields')
    acts=[action(obj[k]) for k in FIELDS]
    validate(acts)
    return acts


def fixtures():
    for i,(_,a) in enumerate(SPEC['checks']):
        w=Sandbox(55300,people=2)
        p,q=w.people.values()
        p.at,q.at=(3,3),(4,3)
        del w.people[q.name]
        q.name='Nilo'
        w.people[q.name]=q
        w.sites[4,3]=dict(what=E,left=3000,most=5000,flow=90)
        for act in parse(json.dumps(dict(zip(FIELDS,a)))):
            if act['do']!='wait':
                assert not w.act(p.name,act).startswith('Not done')
        w.audit()
        assert [(p.at,p.has[E])==((4,3),2772),
                (p.has[E],q.has[E])==(2200,2800),
                p.at==(3,3) and p.has[E]==2500,
                p.memory=='quartz'][i]
