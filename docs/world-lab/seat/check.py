"""No inference. No human observations."""
import copy
from serve import E, SEE, Session, Sandbox, collect, observe, dist

s = Session()
snapshot = copy.deepcopy(s.frames)
for invalid in ([{'do':'place'}], [{'do':'gather'}]*4, [{'do':'test'}]):
    try:
        s.advance(1, invalid)
    except ValueError:
        pass
    else:
        raise AssertionError
assert s.frames==snapshot and s.w.day==1
w=Sandbox(55001,people=8)
for day in range(1,4097):
    obs={p.name:observe(w,p.name) for p in w.awake()}
    for o in obs.values():
        assert all(dist(o['at'],q['at'])<=SEE for q in o['others']+o['sites'])
    orders={n:collect(o) for n,o in obs.items()}
    names=list(orders)
    w.rng.shuffle(names)
    for n in names:
        for a in orders[n]:
            w.act(n,a)
    w.end_day()
    w.audit()
    if not s.w.people[s.name].gone:
        s.advance(day,orders.get(s.name,[]))
        assert w.log == s.w.log
        assert w.rng.getstate()==s.w.rng.getstate()
        assert s.frames[-1]['energy']==w.people[s.name].has[E]/100
        if day==1:
            try:
                s.advance(1,[])
            except ValueError:
                pass
            else:
                raise AssertionError
    if day in (64,512,4096) or not list(w.living()):
        print('After',day,'days, alive',len(list(w.living())),'awake',len(list(w.awake())))
    if not list(w.living()):
        break
print('Controller parity through day', s.w.day-1)
s=Session()
s.advance(1,[{'do':'say','to':'all','text':'fixture'}, {'do':'remember','text':'local notes'}])
assert 'local notes' in s.frames[-1]['view']
assert any('fixture' in v['view'] for n,v in s.views.items() if n!=s.name)
assert s.frames[0]==snapshot[0]
print('Checks passed')
