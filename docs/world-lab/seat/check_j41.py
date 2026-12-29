from copy import deepcopy
from dataclasses import replace
from html import escape
from types import SimpleNamespace
from unittest.mock import patch
from participant import Week
from serve import Sandbox
from common_orders import snapshot, decode, FormatError, OutsideMenu
from forks import state
from check_j23 import choose
from journal import must_fail


def check(d,b):
    ref = deepcopy(d.day.game)
    actions = decode(d,b)
    ref.advance(ref.w.day,actions)
    ref.w.audit()
    choose(d,b.key)
    if b.gathers is not None and b.gathers!=d.day.attempts:
        choose(d,f'count-{b.gathers}')
    assert d.day.direct_plan()==actions
    choose(d,'approve')
    token = d.token
    choose(d,'resolve')
    must_fail(lambda:d.choose(token,'resolve'))
    assert state(d.day)==state(SimpleNamespace(game=ref))
    assert d.records[-1][1]==b.key


def expect(d,b,error):
    try:
        decode(d,b)
    except error:
        return
    raise AssertionError('unavailable order accepted')


if __name__=='__main__':
    for inherited in (False,True):
        d = Week(two_days=True)
        if inherited:
            choose(d,'switch')
        initial = state(d.day)
        text,menu = snapshot(d)
        assert snapshot(d)==(text,menu)
        assert '<pre>'+escape(text)+'</pre>' in d.render().decode()
        speech = next(x for x in menu if x.key=='speak')
        expect(d,replace(speech,slots=('say all hello','wait','wait')),OutsideMenu)
        expect(d,replace(speech,slots=('bad','wait','wait')),FormatError)
        expect(d,replace(speech,gathers=True),FormatError)
        expect(d,replace(speech,key='delegate'),OutsideMenu)
        delegated = next(x for x in menu if x.key=='delegate')
        assert any(x.key!=delegated.key and x.slots==delegated.slots for x in menu)
        changed = deepcopy(d)
        changed.day.proposal = []
        expect(changed,delegated,OutsideMenu)
        for b in menu:
            check(deepcopy(d),b)
        assert state(d.day)==initial
        print('morning',d.ticket,'bundles',len(menu),'distinct commands',len({b.slots for b in menu}))
    def positioned(*args,**kwargs):
        w = Sandbox(*args,**kwargs)
        next(iter(w.people.values())).at = (0,0)
        return w
    with patch('serve.Sandbox',positioned):
        d = Week(two_days=True)
        b = next(x for x in snapshot(d)[1] if d.day.targets.get(x.key)=='Wick')
        check(d,b)
        assert 'tiles away' in d.day.game.frames[-1]['feedback'][0]
        assert not any(e['kind']=='give' for e in d.day.game.w.log)
        print('valid order, native refusal')
