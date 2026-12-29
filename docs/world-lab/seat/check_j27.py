"""Local visibility and target parity."""
import re
from participant import Participant, render_map
from check_j23 import choose
from forks import state
from serve import E

if __name__=='__main__':
    f=dict(at=(0,0),size=10,awake=True,sites=[
        dict(at=(0,0),what=E,left=0),dict(at=(1,1),what='ore',left=2),
        dict(at=(5,0),what='HIDDEN',left=1)],
        others=[dict(at=(0,0),name='<A>'),dict(at=(0,0),name='Bee'),dict(at=(9,9),name='HIDDEN')])
    html=render_map(f,{'site-0-0':'bad','site-1-1':'bad'})
    assert html.count('class="tile')==26 and 'HIDDEN' not in html and '<button' not in html
    assert '&lt;A&gt;' in html and 'Bee' in html and 'E 0.00' in html and 'ore 2.00' in html
    f['awake']=False
    assert 'Bee' not in render_map(f,{})
    for inherited in (False,True):
        d=Participant(two_days=True)
        if inherited:
            choose(d,'switch')
        for action in ('site-4-0','approve','resolve','next','wait','approve','resolve',None):
            before=state(d.day)
            html=d.render().decode()
            keys=re.findall(r'<button [^>]+form="orders"[^>]+value="(site-[^"]+)"',html)
            assert sorted(keys)==sorted(k for k in d.options() if k.startswith('site-'))
            assert not keys or 'id="orders"' in html
            assert html==d.render().decode() and before==state(d.day)
            if action:
                choose(d,action)
    print('Local map checks passed')
