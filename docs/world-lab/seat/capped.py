"""R21. One successful transfer at most. Fixed native actions only."""
from itertools import permutations, product
from fallback import Sandbox, E, LIVE, REACH, dist, command, case


def execute(budget, positions, order, priority, late, cap):
    w = Sandbox(56200, people=3, energy=107)
    p,a,b = w.people.values()
    if budget>=107:
        w.bring(p,E,budget-107)
    else:
        w.spend(p,107-budget,'initial adjustment')
    p.at=(0,0)
    a.at,b.at=(positions[0],0),(0,positions[1])
    targets = (a,b) if priority=='AB' else (b,a)
    for role in order+('night',):
        if role=='A':
            w.do_move(a,dict(to=f'{5-positions[0]},0'))
        elif role=='B':
            w.do_move(b,dict(to=f'0,{5-positions[1]}'))
        elif role==('night' if late else 'P'):
            for q in targets:
                if not cap and dist(p.at,q.at)>REACH:
                    continue
                before=p.has[E]
                w.act(p.name,command('give',q))
                if before-p.has[E]==100:
                    break
    w.audit()
    refusals=sum(e['kind']=='refused' for e in w.log)
    paid=tuple(i for i,q in enumerate((a,b)) if q.has[E]>=LIVE)
    balances=tuple(q.has[E] for q in (p,a,b))
    assert len(paid)<=1 and sum(balances)==budget+198
    return (paid, int(p.has[E]>=LIVE), sum(balances)),balances,refusals


def grid(priority):
    for budget,late in product((100,200,315),(False,True)):
        rows=[]
        for positions,order in product(product((2,3),repeat=2),permutations('PAB')):
            args=budget,positions,order,priority
            target=case('selector',*args)
            capped,balances,refused=execute(*args,late,True)
            selected,other,skipped=execute(*args,late,False)
            assert skipped==0 and capped==selected and balances==other
            if late:
                assert capped==target
            rows.append((capped[0]==target[0],capped[1],len(capped[0]),refused>0,refused))
        yield budget,late,*map(sum,zip(*rows))


if __name__=='__main__':
    rows=list(grid('AB'))
    assert rows==list(grid('BA'))
    for row in rows:
        print(*row)
