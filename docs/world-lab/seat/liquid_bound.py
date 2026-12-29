"""Accounting in integer hundredths. No hosted observations."""
from itertools import product
from math import ceil,log
from route_bound import draw

def solo(plan):
    sites=[170,170]
    at=net=0
    for cmd in plan:
        if cmd=='M':
            at=1-at
            net-=16
        if cmd=='G':
            n=draw(sites[at])
            sites[at]-=n
            net+=n-20
    return net

def main():
    choices={''.join(p):solo(p) for p in product('WGM',repeat=3)}
    assert max(choices.values())==129
    assert max(v for p,v in choices.items() if 'M' in p)==120
    assert solo('GGG')==110
    for initial in (118,140):
        for report in (0,1):
            grant=max(0,20-(initial-100-report))
            print(initial,report,grant)
    assert round(310*.55)>=170
    last=ceil(log(.5/(310*1.45))/log(.991))
    assert 310*1.45*.991**last<.5<=310*1.45*.991**(last-1)
    print('zero from',last)
    for n in (170,169):
        print(n,draw(n),draw(n-draw(n)))
if __name__=='__main__':main()
