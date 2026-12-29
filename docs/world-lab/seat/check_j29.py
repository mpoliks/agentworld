"""Synthetic local replay and provenance checks."""
from html import escape
from participant import Participant, replay
from check_j17 import resolve
from check_j23 import choose
from check_j26 import clean
from journal import must_fail
from forks import state

if __name__=='__main__':
    for inh in (False,True):
        for first in ('delegate','site-4-0','short','give'):
            d=Participant(two_days=True)
            d.start(inh)
            choose(d,'note')
            choose(d,'decline')
            choose(d,'change')
            key=next(iter(d.day.targets)) if first=='give' else first
            if first=='short':
                choose(d,'site-4-0')
                choose(d,'count-1')
                choose(d,'approve')
                choose(d,'resolve')
            else:
                resolve(d,key)
            assert b'Your two decisions' not in d.render()
            choose(d,'next')
            assert b'Your two decisions' not in d.render()
            resolve(d,'wait')
            g=d.day.game
            if inh:
                g.frames[0]['view']='SENTINEL'
                g.frames[-3]['feedback']=['SENTINEL']
            g.views[list(g.views)[1]]['view']='SENTINEL'
            before=state(d.day)
            html=d.render().decode()
            clean(html)
            assert html==d.render().decode() and before==state(d.day)
            assert 'new_direct_note' not in html and '<form' not in html
            part=html.split('Your two decisions')[1]
            assert part.count('<summary>Day ')==2 and 'Wait · No action issued' in part
            assert ('Delegated collector' in part)==(first=='delegate')
            for a,b in zip(g.frames[-3:],g.frames[-2:]):
                assert f"Day {a['day']} ·" in part
                delta=(round(b['energy']*100)-round(a['energy']*100))/100
                assert f'{delta:+.2f} energy' in part
                assert all(escape(msg) in part for msg in b['feedback'])
            assert 'unavailable' in replay((d.previous.record,d.day.record),g.frames[-3:][::-1])
        d.start(inh)
        choose(d,'site-4-0')
        choose(d,'approve')
        before=state(d.day)
        original=d.day.direct_plan()
        d.day.choice='delegate'
        assert d.day.direct_plan()==original
        must_fail(lambda:choose(d,'resolve'))
        assert before==state(d.day) and not hasattr(d.day,'record')
    print('Eight local replays and two controller substitutions checked')
