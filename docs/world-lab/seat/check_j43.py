from copy import deepcopy
from unittest.mock import patch
from reviewed_week import ReviewedWeek
from check_j41 import check, choose, snapshot, Sandbox, state, must_fail
from participant import Week


def play(d,*steps):
    for step in steps:
        choose(d,step)


if __name__=='__main__':
    for inh in (False,True):
        base = ReviewedWeek(two_days=True)
        reference = Week(two_days=True)
        if inh:
            for d in (base,reference):
                choose(d,'switch')
        _,menu = snapshot(base)
        for b in menu:
            check(deepcopy(base),b)
        d = deepcopy(base)
        route = next(b.key for b in menu if b.gathers==2)
        choose(d,route)
        stale=d.token
        choose(d,'count-1')
        must_fail(lambda:d.choose(stale,'approve'))
        assert d.stage=='review' and d.day.attempts==1 and not d.day.approved
        play(d,'decline','change','delegate','approve','revoke')
        must_fail(lambda:choose(d,'resolve'))
        choose(d,'change')
        assert state(d.day)==state(base.day) and not d.records
        delegated = next(b for b in menu if b.key=='delegate')
        same = next(b for b in menu if b.key!='delegate' and b.slots==delegated.slots)
        for fault in ('controller','menu','view','branch'):
            d=deepcopy(base)
            play(d,'delegate','approve')
            if fault=='controller':
                d.day.choice,d.day.attempts=same.key,same.gathers
                assert d.day.direct_plan()==d.day.proposal
            if fault=='menu':
                d.labels['note']='changed'
            if fault=='view':
                d.day.game.views[d.day.game.name]['view']+='!'
            if fault=='branch':
                d.day.branch+='!'
            must_fail(lambda:choose(d,'resolve'))
            assert not d.records
            choose(d,'revoke')
        d=deepcopy(base)
        d.labels['note']='changed'
        must_fail(lambda:choose(d,'note'))
        d=deepcopy(base)
        for i,k in enumerate(('delegate','wait','note','delegate','wait','delegate','wait')):
            for desk in (d,reference):
                if i:
                    choose(desk,'next')
                assert desk.stage=='choose' and not desk.day.approved and not desk.day.choice
                play(desk,k,'approve','resolve')
            assert state(d.day)==state(reference.day) and d.records==reference.records
        assert d.render()==reference.render()
        print(len(menu),'bundles, stale, decline, revocation, tamper and week parity passed')
    def positioned(*args,**kwargs):
        w=Sandbox(*args,**kwargs)
        next(iter(w.people.values())).at=(0,0)
        return w
    with patch('serve.Sandbox',positioned):
        d=ReviewedWeek(two_days=True)
        check(d,next(b for b in snapshot(d)[1] if d.day.targets.get(b.key)=='Wick'))
        assert 'tiles away' in d.day.game.frames[-1]['feedback'][0]
        print('Native refusal retained')
