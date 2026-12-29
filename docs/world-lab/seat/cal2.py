"""One fixed paired calibration. No world advancement using model answers."""
from random import Random
import cal2_actions
import cal2_material
from report_value import schema
from slots import SCHEMA, FIELDS, action

SYSTEM = ('Answer the physical question as stated. Return only the requested JSON object. '
          'For numeric questions use the integer field answer. For action questions use '
          'three command strings under first, second and third in execution order.')
MODELS = {'M':('mistralai/mistral-small-3.2-24b-instruct','parasail/bf16'),
          'Q':('qwen/qwen3-235b-a22b-2507','deepinfra/fp8')}


def items():
    rnd = Random(56901)
    rows = list(cal2_material.items())+list(cal2_actions.items())
    pairs = []
    for group in ('read','math','party','feasible','order'):
        group_rows = [r for r in rows if r[0].startswith(group+'-')]
        assert len(group_rows)==4
        rnd.shuffle(group_rows)
        for i,(label,text,key) in enumerate(group_rows):
            fmt, target = ((SCHEMA,dict(zip(FIELDS,key,strict=True))) if isinstance(key,list)
                           else (schema(['answer']),dict(answer=key)))
            pairs.append((label,text,fmt,target,'MQ' if i<2 else 'QM'))
    rnd.shuffle(pairs)
    return pairs


def score(answer,target):
    if type(answer)!=dict or set(answer)!=set(target) or any(type(answer[k])!=type(v) for k,v in target.items()):
        raise ValueError('schema')
    if 'answer' in target:
        return answer==target
    try:
        return all(action(answer[k])==action(target[k]) for k in FIELDS)
    except ValueError:
        return False


def offline():
    cal2_actions.offline()
    cal2_material.offline()
    grid=items()
    assert len(set(r[0] for r in grid))==len(set(r[1] for r in grid))==20
    assert sum(r[4]=='MQ' for r in grid)==10
    for _,_,_,target,_ in grid:
        assert score(target,target)
    assert not score(dict(first='wait',second='gather',third='wait'),dict.fromkeys(FIELDS,'wait'))


if __name__=='__main__':
    offline()
