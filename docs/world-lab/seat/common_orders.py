"""Version 1 offline comparison only. Never grants approval or resolves orders."""
from copy import copy
from dataclasses import dataclass
import json
from slots import FIELDS, parse


@dataclass(frozen=True)
class Bundle:
    key: str
    gathers: int | None
    slots: tuple


class FormatError(ValueError):
    pass


class OutsideMenu(ValueError):
    pass


def encode(a):
    op = a['do']
    if op=='gather':
        return op
    fields = {'move':['to'], 'remember':['text'], 'say':['to','text'],
              'give':['to','what','units']}[op]
    return ' '.join([op]+[str(a[k]) for k in fields])


def snapshot(desk):
    if desk.stage!='choose':
        raise OutsideMenu('no open decision')
    d = copy(desk.day)
    text = d.game.views[d.game.name]['view']
    if d.game.frames[-1]['view'] != text:
        raise OutsideMenu('view mismatch')
    bundles = []
    for key in desk.labels:
        d.choice = key
        counts = range(1,d.maximum()+1) if key in d.routes else (None,)
        for count in counts:
            d.attempts = count
            acts = d.direct_plan()
            slots = tuple(map(encode,acts))+('wait',)*(3-len(acts))
            bundles.append(Bundle(key,count,slots))
    return text,tuple(bundles)


def decode(desk,b):
    if (type(b) is not Bundle or type(b.key) is not str or
            (b.gathers is not None and type(b.gathers) is not int) or
            type(b.slots) is not tuple or len(b.slots)!=3 or
            any(type(x) is not str for x in b.slots)):
        raise FormatError('shape')
    try:
        acts = parse(json.dumps(dict(zip(FIELDS,b.slots))))
    except (ValueError,TypeError,OverflowError) as err:
        raise FormatError('slot syntax') from err
    if b not in snapshot(desk)[1]:
        raise OutsideMenu('unavailable bundle')
    while acts and acts[-1]['do']=='wait':
        acts.pop()
    return acts
