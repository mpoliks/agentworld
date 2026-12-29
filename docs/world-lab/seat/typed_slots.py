"""Strict three-slot wire format for energy-only worlds. No inferred fields."""
from serve import validate

def record(**fields):
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)

def variant(name,**fields):
    return record(do=dict(type='string',enum=[name]),**fields)

WORD=dict(type='string')
COORD=dict(type='integer',minimum=0,maximum=7)
OPTIONS=[variant('wait'),variant('gather'),variant('move',x=COORD,y=COORD),
         variant('give',to=WORD,resource=dict(type='string',enum=['energy']),
                 hundredths=dict(type='integer',minimum=1,maximum=100000)),
         variant('remember',text=WORD),variant('say',to=WORD,text=WORD)]
FIELDS=('first','second','third')
SCHEMA=record(**{k:dict(anyOf=OPTIONS) for k in FIELDS})

def decode(a):
    if type(a)!=dict: raise ValueError('object')
    options=[v for v in OPTIONS if a.get('do') in v['properties']['do']['enum']]
    if not options or set(a)!=set(options[0]['required']): raise ValueError('shape')
    for k,f in options[0]['properties'].items():
        x=a[k]
        if f['type']=='integer':
            if type(x)!=int or not f['minimum']<=x<=f['maximum']: raise ValueError('range')
        elif type(x)!=str or not x.strip() or x.strip()!=x or len(x)>400 or x not in f.get('enum',[x]):
            raise ValueError('text')
    if 'to' in a and len(a['to'].split())!=1: raise ValueError('name')
    if a['do']=='move': return dict(do='move',to=f"{a['x']},{a['y']}")
    if a['do']=='give': return dict(do='give',what=a['resource'],to=a['to'],units=a['hundredths']/100)
    return dict(a)

def parse(obj):
    if type(obj)!=dict or set(obj)!=set(FIELDS): raise ValueError('slots')
    acts=[decode(obj[k]) for k in FIELDS]
    validate(acts)
    return acts

def offline():
    from slots import action
    from serve import Sandbox
    from copy import deepcopy
    w=Sandbox(57803,people=2)
    a,b=w.people.values()
    a.at,b.at=(1,1),(2,1)
    w.sites[a.at]=dict(what='energy',left=4000,most=5000,deep=0,flow=90)
    give=dict(do='give',to=b.name,resource='energy',hundredths=117)
    for obj,old in [(give,f'give {b.name} energy 1.17'),(dict(do='move',x=3,y=2),'move 3,2'),
                    (dict(do='say',to=b.name,text='a b'),f'say {b.name} a b'),
                    (dict(do='remember',text='123'),'remember 123'),(dict(do='gather'),'gather'),
                    (dict(do='wait'),'wait'),(dict(give,hundredths=99999),f'give {b.name} energy 999.99')]:
        act=decode(obj)
        assert act==action(old)
        if act['do']=='wait':continue
        one,two=deepcopy(w),deepcopy(w)
        assert one.act(a.name,act)==two.act(a.name,action(old))
        one.audit()
        assert one.log==two.log and one.view(a.name)==two.view(a.name) and one.view(b.name)==two.view(b.name)
    for bad in [{k:v for k,v in give.items() if k!=field} for field in give]+[
            dict(give,hundredths=True),dict(give,hundredths=0),dict(give,hundredths=2.1),
            dict(give,resource='metal'),dict(do='run'),dict(do='wait',text='no'),
            dict(do='move',x=8,y=0),dict(do='say',to='',text='a')]:
        try: decode(bad)
        except ValueError: continue
        raise AssertionError(bad)
if __name__=='__main__': offline()
