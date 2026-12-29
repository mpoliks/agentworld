"""Four-stock comparison. Codes are observed early destinations or waiting."""
from itertools import product
from functools import lru_cache
from crossing_bound import own, draws

STOCK=(45,82,130,165)
SIDE=[max(own(n,a) for a in ('W','P','PP')) for n in STOCK]
T=range(4)
PAIR=list(product(T,repeat=2))
C=own(185,'CC')
BOTH=sum(draws(185,4))-80-32
def joint(i,j,a,b):
    if a==b=='C': return BOTH
    return (C if a=='C' else SIDE[i])+(C if b=='C' else SIDE[j])

@lru_cache(None)
def delayed(left,right):
    return max(sum(joint(i,j,a[u],b[v]) for u,i in enumerate(left) for v,j in enumerate(right))
               for a in product('PC',repeat=len(left)) for b in product('PC',repeat=len(right)))

def solve(a,b):
    total=delayed(tuple(i for i in T if a[i]=='W'),tuple(j for j in T if b[j]=='W'))
    for i,j in PAIR:
        x,y=a[i],b[j]
        if x==y=='W': continue
        if x=='W': x='P' if y=='C' else 'C'
        if y=='W': y='P' if x=='C' else 'C'
        total+=joint(i,j,x,y)
    return total

if __name__=='__main__':
    codes=list(product('PCW',repeat=4))
    best=max((solve(a,b),a,b) for a,b in product(codes,repeat=2))
    ideal=sum(C+max(SIDE[i],SIDE[j]) for i,j in PAIR)
    print(SIDE,delayed(tuple(T),tuple(T)),best,ideal,ideal-32,ideal-16)
