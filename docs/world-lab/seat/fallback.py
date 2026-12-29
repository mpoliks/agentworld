"""R20. Fixed native actions only. No submitted code or world advancement."""
from itertools import permutations, product
from native_payment import Sandbox, Program, PLACE, RUN, E, command
from scripts.swarm.native.sandbox import LIVE, REACH, dist, STEP


def case(mode, budget, distances, order, priority):
    w = Sandbox(56200,people=3,energy=107)
    p,a,b = w.people.values()
    if budget>=107:
        w.bring(p,E,budget-107)
    else:
        w.spend(p,107-budget,'initial adjustment')
    p.at=(0,0)
    a.at,b.at=(distances[0],0),(0,distances[1])
    targets = [a,b] if priority=='AB' else [b,a]
    if mode=='service':
        if budget<PLACE+RUN:
            return None
        z=Program(1,p.at,p.name,'','inert',1)
        w.programs[1]=z
        w.spend(p,PLACE,'placing a program')
        w.do_give(p,command('give',z,RUN))
        w.do_let(p,command('let',z))
    def both():
        for q in targets:
            w.act(p.name,command('give',q))
    for role in order:
        if role=='P':
            if mode=='direct':
                both()
        else:
            q,dest = ((a,f'{5-distances[0]},0') if role=='A'
                      else (b,f'0,{5-distances[1]}'))
            w.do_move(q,dict(to=dest))
    near = [q for q in targets if dist(p.at,q.at)<=REACH]
    if mode=='late':
        both()
    if mode=='selector' and near:
        w.do_give(p,command('give',near[0]))
    if mode=='service':
        w.spend(z,RUN,'running programs')
        if near:
            w.program_act(z,command('take',p))
            w.program_act(z,command('give',near[0]))
        assert z.has[E]==0
    w.audit()
    total=sum(q.has[E] for q in (p,a,b))
    assert total==budget+214-2*STEP-(PLACE+RUN if mode=='service' else 0)
    paid=tuple(i for i,q in enumerate((a,b)) if q.has[E]>=LIVE)
    assert all(q.has[E] in (99,199) for q in (a,b))
    return paid, int(p.has[E]>=LIVE), total


def grid(priority):
    for budget in (100,200,315):
        for mode in ('idle','direct','late','selector','service'):
            results=[]
            for positions in product((2,3),repeat=2):
                for order in permutations('PAB'):
                    target=case('selector',budget,positions,order,priority)[0]
                    row=case(mode,budget,positions,order,priority)
                    if row is not None:
                        paid,awake,total=row
                        results.append((paid==target,len(paid)>1,awake,len(paid),total))
            if results:
                assert len(results)==24 and len({r[-1] for r in results})==1
                yield budget,mode,*map(sum,zip(*(r[:-1] for r in results))),results[0][-1]


if __name__=='__main__':
    assert (LIVE,REACH,STEP,PLACE,RUN)==(100,2,8,100,15)
    rows=list(grid('AB'))
    assert rows==list(grid('BA'))
    for row in rows:
        print(*row)
