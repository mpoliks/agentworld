"""Two possible destinations on the 8x8 map. No hosted calls."""
from itertools import product, combinations
from serve import SEE, dist
from scripts.swarm.native.sandbox import FAR, STEP

def routes(start, sites):
    direct = [dist(start,s) for s in sites]
    return min((max(dist(start,x)+dist(x,s)-d for s,d in zip(sites,direct)),x)
               for x in product(range(8),repeat=2)
               if dist(start,x)<=FAR and all(dist(x,s)<=SEE for s in sites))

def audit():
    from collections import Counter
    counts=Counter()
    for start in product(range(8),repeat=2):
        hidden=[s for s in product(range(8),repeat=2) if SEE<dist(start,s)<=FAR]
        for sites in combinations(hidden,2):
            loss,via=routes(start,sites)
            counts[loss]+=1
    print(counts)
    print(routes((1,1),[(7,1),(1,7)]))
if __name__=='__main__': audit()
