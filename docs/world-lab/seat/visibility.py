"""J14. Scripted requests only. No imports of provider or archive adapters."""
import ast
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import patch
from serve import E, ROOT, Sandbox


def native_day():
    path=ROOT/'scripts/swarm/native/sandbox_run.py'
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='c825daa7c96f798e245e28a8e2e09d3cae49cd81c070b377a4432f3d76e1bc2b':
        raise ValueError('review changed runner before testing')
    fn,=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='one_day']
    # Preserve the three-look loop. System instructions and schema are unused by the mock.
    env=dict(json=json,STEPS=3,THINK=60,HOW='',SAY={},E=E,
             hosted=SimpleNamespace(Refused=ConnectionError))
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),env)
    return env['one_day']


def exercise(day, sender_first, looks, kind='give', count=1):
    w=Sandbox(55001,people=2,size=8)
    a,b=w.people.values()
    a.at=b.at=(2,2)
    markers=[f'fixture_{i}_end' for i in range(count)]
    seen={}
    def ask(req):
        _,d,k,name=req['seed'].split(':')
        d,k=int(d),int(k)
        if name==b.name:
            seen[d,k]=tuple(any(m in x['content'] for x in req['messages']
                                if x['role']=='user') for m in markers)
        acts=[]
        if name==a.name and d==k==1:
            acts=[dict(do=kind,to=b.name,text=m,what=E,units=1) for m in markers]
        more=name==b.name and d==1 and k<looks
        return dict(content=json.dumps(dict(acts=acts,more=more)),tokens=0)

    def order(names):
        names.sort(key=lambda n:(n==a.name)!=sender_first)

    minds=SimpleNamespace(of=lambda w,n:'mock',ask={'mock':ask},usual={'mock':1})
    with patch.object(w.rng,'shuffle',side_effect=order):
        for _ in range(2):
            day(w,minds,SimpleNamespace(map=map))
            w.audit()
    events=[e for e in w.log if e['kind']==kind]
    target=b.name if kind=='give' else [b.name]
    assert len(events)==count and all(e['by']==a.name and e['to']==target for e in events)
    if kind=='give':
        assert sum(e['units'] for e in events)==100*count
    assert set(seen)=={(1,k) for k in range(1,looks+1)}|{(2,1)}
    assert not any(seen[1,1])
    return seen


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    day=native_day()
    for sender_first,looks,first in [(True,3,(1,2)),(False,3,(1,3)),
                                    (False,2,(2,1)),(True,1,(2,1))]:
        seen=exercise(day,sender_first,looks)
        assert [k for k,v in seen.items() if v[0]]==[
            k for k in seen if k[0]==first[0] and k>=first]
    for kind in ('give','say'):
        seen=exercise(day,True,2,kind,9)
        assert seen[1,2]==(False,)+(True,)*8
        assert not any(seen[2,1])
    print('J14 four timing and two truncation fixtures passed')
