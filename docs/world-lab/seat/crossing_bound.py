"""Finite two-person convention comparison. Units of 0.01 energy."""
from itertools import product
from fractions import Fraction
from route_bound import draw
STOCK=(65,105,135)
OPTIONS=('W','P','PP','C','CC')
RULES=list(product(OPTIONS,repeat=3))
STATES=list(product(range(3),repeat=2))

def own(n,cmd):
    if cmd=='W': return 0
    stock=185 if cmd.startswith('C') else n
    return sum(draws(stock,len(cmd)))-20*len(cmd)-16

def draws(stock,count):
    for _ in range(count):
        got=draw(stock)
        yield got
        stock-=got

def joint(i,j,a,b):
    if a.startswith('C') and b.startswith('C'):
        return sum(draws(185,len(a+b)))-20*len(a+b)-32
    return own(STOCK[i],a)+own(STOCK[j],b)

def main():
    lookup={(i,j,a,b):joint(i,j,a,b) for i,j in STATES for a,b in product(OPTIONS,repeat=2)}
    best=max((sum(lookup[i,j,r[i],s[j]] for i,j in STATES),r,s) for r,s in product(RULES,repeat=2))
    print('blind',best)
    side=[max((own(n,a),a) for a in ('W','P','PP')) for n in STOCK]
    print('side',side)
    oracle=sum(115+side[max(i,j)][0] for i,j in STATES)
    assert oracle==sum(max(lookup[i,j,a,b] for a,b in product(OPTIONS,repeat=2)) for i,j in STATES)
    print('informed',oracle,'net gain per person',Fraction(oracle-18-best[0],18))
    print('independent uniform site',Fraction(sum(lookup[i,j,a,b] for i,j in STATES for a,b in product((side[i][1],'CC'),(side[j][1],'CC'))),36))
if __name__=='__main__':main()

def silent():
    # Early C/P commits to two or fewer draws at that site, W can still take either.
    # After waiting, the other worker's location (or absence) is observed.
    # For each early rule pair optimize the late joint choices by observation group.
    first=list(product('PCW',repeat=3))
    def options(x,n):
        return ('CC',) if x=='C' else (('P' if n==0 else 'PP'),) if x=='P' else ('CC','P' if n==0 else 'PP')
    def solve(r,s):
        # If both wait, each sees only own stock and that the other waited.
        # Otherwise only one remains to choose. The committed side is known.
        total=0
        both=[]
        for i,j in STATES:
            if r[i]==s[j]=='W':
                both.append((i,j))
            else:
                total+=max(joint(i,j,a,b) for a,b in product(options(r[i],i),options(s[j],j)))
        if both:
            late=list(product(*(options('W',i) for i in range(3))))
            total+=max(sum(joint(i,j,a[i],b[j]) for i,j in both) for a,b in product(late,repeat=2))
        return total
    print('silent restricted',max((solve(r,s),r,s) for r,s in product(first,repeat=2)))
if __name__=='__main__':silent()
