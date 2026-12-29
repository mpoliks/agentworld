"""Fresh synthetic native fixtures. No callbacks to providers."""
from liquid8 import Sandbox,E,W,G,day,give,bundle
from liquid_bound import solo
from itertools import product

def fixture(balance):
    w=Sandbox(60481,people=2,energy=0)
    a,b=w.people.values()
    a.at,b.at=(1,5),(3,5)
    w.bring(a,E,balance)
    w.bring(b,E,500)
    a.awake=False
    a.asleep=1
    a.full=400
    w.sites={at:dict(what=E,left=170,most=170,flow=310,deep=0) for at in (a.at,b.at)}
    w.audit()
    return w

def settle(w,first,second):
    return day(w,'T',lambda k,v,s:bundle([first,second][int(k[-1])]))

def test():
    plans=list(product('WGM',repeat=3))
    assert max(map(solo,plans))==129
    assert max(solo(p) for p in plans if 'M' in p)==120
    for balance in (62,84):
        minimum=120-balance
        for amount in (99-balance,100-balance,minimum-1,minimum,120):
            w=fixture(balance)
            a,b=w.people
            settle(w,[],[give(a,amount),G,G])
            assert w.people[a].awake==(balance+amount>=100)
            assert w.people[b].has[E]==529-amount
            row=settle(w,[G,G,W],[G,G,W])
            got=sum(e['got'] for e in row['events'] if e['kind']=='gather' and e['by']==a)
            assert (got>0)==(amount>=minimum)
            print(balance,amount,got)
        for amount in (minimum,120):
            for recycle in (False,True):
                w=fixture(balance)
                a,b=w.people
                settle(w,[],[give(a,amount),G,G])
                paid=0
                for d in range(1,6):
                    payment=29+(amount-minimum if recycle and d==1 else 0)
                    r=settle(w,[G,G,give(b,payment)],[G,G,W])
                    assert r['stocks']==[170,170]
                    paid+=payment
                    assert w.people[a].has[E]>=20 and w.people[a].awake
                    assert w.people[b].has[E]==500+29*(d+1)-amount+paid
                    if paid>amount:
                        print('ahead',balance,amount,recycle,d)
                        break
                else: raise AssertionError('no repayment')
if __name__=='__main__':test()
