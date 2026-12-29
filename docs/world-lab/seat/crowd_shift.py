"""One-day best response at a shared site after both arrived and gathered twice."""
from copy import deepcopy
from crowd_world import setup,run_day,G,WAIT

def first():
    w=setup(58187,False)
    run_day(w,'A',lambda label,v:[dict(do='move',to='1,3'),G,G])
    return w

def compare(w):
    rows={}
    for shift in [(0,0),(0,1),(1,0),(1,1)]:
        results=[]
        for i in [0,1]:
            x=deepcopy(w)
            names=list(x.people)
            if i: names.reverse()
            start=[p.has['energy'] for p in x.people.values()]
            for n in names:
                cmds=[dict(do='move',to='5,3'),G,G] if shift[list(x.people).index(n)] else [G]*3
                for a in cmds: assert not x.act(n,a).startswith('Not done')
            x.end_day()
            x.audit()
            results.append([p.has['energy']-initial for p,initial in zip(x.people.values(),start)])
        rows[shift]=tuple((a+b)/2 for a,b in zip(*results))
    return rows

if __name__=='__main__':
    w=first()
    print([x['left'] for x in w.sites.values()])
    print(compare(w))
    assert compare(w)=={(0,0):(223,223),(0,1):(268,232),(1,0):(232,268),(1,1):(203,203)}
