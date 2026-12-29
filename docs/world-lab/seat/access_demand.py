"""ACCESS. Same matter and public initial holdings, two ownership distributions."""
from use_world import setup as base, advance, ENERGY, RAW
from open2_rules import rules, action, validate
from report_value import schema
from scripts.swarm.native.sandbox import E
MODEL = 'qwen/qwen3-235b-a22b-2507'
ARMS = {'C': (True,), 'D': (False,)}
SEED = 57682
CHECKS = (
 (True, 'With 15 energy at 1,3 and 3.40 kit, give Uma at 2,3 exactly 1.12 kit then move to 1,4 and gather.', ['give Uma kit 1.12','move 1,4','gather']),
 (True, 'You have 15 energy, 2 metal and 4 stone. Make exactly 1.30 kit if possible. Leave all other slots unused.', ['make kit 1.30','wait','wait']),
 (True, 'An energy gather started with 1.01 kit. How many hundredths of kit are left immediately afterwards? Return kit_left.', {'kit_left':99}),
 (True, 'At 1,2 with 10 energy and 0.90 kit, send only Uma at 2,2 the word pine if your current kit increases energy yield, or oak if it does not. Leave other slots unused.', ['say Uma oak','wait','wait']),
)

def system(_, numeric=False):
    s = rules(True).replace('Other inhabitants’ inventories are private.',
        'On morning one everyone sees initial kit holdings. Other inventories are private.')
    if numeric:
        s = s.replace('No explanation, just the three fields.', 'Return the requested integer field only.')
    return s

def setup(seed, concentrated):
    w = base(seed, True)
    for p, n in zip(w.people.values(), (360,0,0) if concentrated else (120,120,120), strict=True):
        change = n - p.has['kit']
        p.has['kit'] = n
        for k,r in [('metal',1),('stone',2)]:
            w.made[k] += change*r - p.has[k]
            del p.has[k]
    w.audit()
    return w

def run_day(w,arm,ask):
    extra = ''
    if w.day == 1:
        extra = '\nInitial kit holdings: ' + ', '.join(f"{p.name} {p.has['kit']/100:.2f}" for p in w.people.values())
    return advance(w,arm,lambda label,view:ask(label,view+extra))

def offline():
    import json
    from copy import deepcopy
    for _,_,x in CHECKS:
        if isinstance(x,list): validate([action(a) for a in x])
    c,d = [setup(57782,k) for k in (True,False)]
    assert c.made==d.made and c.sites==d.sites and c.rng.getstate()==d.rng.getstate()
    a,b,_=c.people
    def step(w,orders):
        def ask(label,v):
            assert ('Initial kit holdings:' in v)==(w.day==1)
            acts=orders.get(int(label[-1]),[])
            return [action(s) for s in acts+['wait']*(3-len(acts))]
        return run_day(w,'mock',ask)
    for w in [deepcopy(c),d]:
        step(w,{0:[f'give {b} kit 1.20']} if w is not d else {})
        row=step(w,{1:['move 5,3','gather']})
        assert row['results'][b][1]['energy_delta']==355 and w.people[b].has['kit']==118
    step(c,{1:['move 2,2','gather','move 4,4']})
    step(c,{1:['gather','make kit 1.20','move 5,3']})
    row=step(c,{1:['gather']})
    assert row['results'][b][0]['energy_delta']==355 and c.people[b].has['kit']==118
    c.audit()
    for n in (101,90):
        w=setup(57783,True)
        p,q,_=w.people.values()
        p.has['kit'],q.has['kit']=n,360-n
        p.at=ENERGY[0]
        row=step(w,{0:['gather']})
        assert p.has['kit']==(99 if n==101 else 90)
        assert row['results'][p.name][0]['energy_delta']==(355 if n==101 else 280)
if __name__=='__main__': offline()
