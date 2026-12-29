"""Fixed plans and clairvoyant upper bounds, in hundredths before upkeep."""
from itertools import product
from fractions import Fraction
PLANS=[''.join(p) for p in product('WGM',repeat=3)]
STATES=list(product((28,275),('idle','before','after')))

def draw(n):
    return min(n,round(300*(0.25+0.75*min(1,n/3000))))

def gain(now,away,state,plan):
    growth,rival=state
    energy={'W':0,'G':draw(9)-20,'M':-16}[now]
    at=int(now=='M')
    stock=[min(275,growth+(0 if now=='G' else 9)),away]
    for i,x in enumerate(plan):
        if i==0 and rival=='before': stock[0]-=draw(stock[0])
        if x=='G':
            got=draw(stock[at])
            energy+=got-20
            stock[at]-=got
        if x=='M':
            at=1-at
            energy-=16
        if i==0 and rival=='after': stock[0]-=draw(stock[0])
    return energy

def main():
    for away in (185,310):
        for now in 'WGM':
            matrix=[[gain(now,away,state,p) for p in PLANS] for state in STATES]
            best=list(map(max,matrix))
            fixed,p=max((sum(col),p) for p,col in zip(PLANS,zip(*matrix)))
            assert fixed<=sum(best)
            print(away,now,best,Fraction(fixed,6),p,Fraction(sum(best),6))
if __name__=='__main__': main()
