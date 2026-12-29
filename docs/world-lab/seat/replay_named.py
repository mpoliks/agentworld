"""Offline representation check for already settled synthetic SplitWeek decisions."""
from copy import deepcopy
from types import SimpleNamespace
import json
from named_slots import parse,FIELDS
from forks import state
from check_j47 import pair,choose,SplitWeek


def encode(a):
    op=a['do']
    if op=='give':
        return dict(do=op,recipient_name=a['to'],resource=a['what'],hundredths=round(a['units']*100))
    if op=='say':
        if a['to']=='all':
            return dict(do='broadcast',text=a['text'])
        return dict(do=op,recipient_name=a['to'],text=a['text'])
    if op=='move':
        x,y=map(int,a['to'].split(','))
        return dict(do='move',x=x,y=y)
    return dict(a)


def roundtrip(row):
    day,key,entries=row
    original=[dict(x) for x in entries]
    if len(original)>3 or any(x['do']=='wait' for x in original):
        raise ValueError('unsupported explicit padding')
    slots=[encode(x) for x in original]+[dict(do='wait')]*(3-len(entries))
    result=parse(json.loads(json.dumps(dict(zip(FIELDS,slots)))))
    while result and result[-1]['do']=='wait':
        result.pop()
    if result!=original:
        raise ValueError('lossy encoding')
    return day,result


def offline():
    for inherited in (False,True):
        d=SplitWeek(two_days=True)
        if inherited: choose(d,'switch')
        ref=deepcopy(d.day.game)
        pair(d,*list(d._near())[:2],29,71)
        for choice in [None,'speak','note','delegate','wait','wait','wait']:
            if choice:
                for k in ['next',choice,'approve','resolve']: choose(d,k)
            day,acts=roundtrip(d.records[-1])
            assert day==ref.w.day
            ref.advance(day,acts)
            ref.w.audit()
            assert state(d.day)==state(SimpleNamespace(game=ref))
        assert len(d.records)==7
        print('inherited',inherited,'seven matched settlements')

if __name__=='__main__': offline()
