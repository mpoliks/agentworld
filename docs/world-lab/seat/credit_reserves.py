"""R9. Arithmetic on R8 balance sheets, in hundredths. No new histories."""
from credit_timing import fixture
from serve import E
from scripts.swarm.native.sandbox import LIVE,GATHER,FULL,WORKS


def receipt(s):
    return min(s,round(FULL*(.25+.75*min(1,s/3000))*100/100))


def ceiling(cash,s):
    gross=steps=0
    while receipt(s)>GATHER:
        gain=receipt(s)
        s-=gain
        gross+=gain
        steps+=1
    return cash+gross-GATHER*steps,steps,s


def verify(cash,stock):
    # Independent isolated rule check. Preserve the actual start, even for
    # low balances. The other seat waits, with no transfer or production.
    w=fixture()
    lender,p=w.people.values()
    w.bring(p,E,cash-p.has[E])
    site=w.sites[p.at]
    site['left']=stock
    cap,n,residual=ceiling(cash,stock)
    days=0
    minimum=cash
    for i in range(n):
        minimum=min(minimum,cash)
        assert p.awake and cash>=GATHER
        gain=receipt(stock)
        w.act(p.name,dict(do='gather'))
        stock-=gain
        cash+=gain-GATHER
        assert p.has[E]==cash and site['left']==stock
        if (i+1)%WORKS==0 or i+1==n:
            assert cash>=LIVE
            cash-=LIVE
            days+=1
            w.end_day()
            assert p.awake and p.has[E]==cash
            if days==5:
                fifth=(cash,stock)
    assert cash+LIVE*days==cap and stock==residual
    return n,minimum,fifth,days,cash,stock,cap,cap//LIVE


if __name__=='__main__':
    assert all(receipt(i)<=receipt(i+1) for i in range(4500))
    assert WORKS==3 and LIVE==100 and GATHER==20
    print('case, gathers, min pre-gather, (day 5 cash, stock), harvest days, cash, stock, cap, nights')
    for timing,paid,held in [('early',(920,3000),(1600,2700)),('late',(80,3900),(760,3600))]:
        a=verify(*paid)
        b=verify(*held)
        print(timing,'paid',a)
        print(timing,'kept',b)
        assert a[0]==b[0]+1 and b[6]-a[6]==400
        for borrower,lender in ((a,3999),(b,3599)):
            maximum,_,_=ceiling(lender,3000)
            assert borrower[6]+maximum==10199
            assert borrower[7]+maximum//LIVE==10199//LIVE
    print('lender paid',verify(3999,3000))
    print('lender unpaid',verify(3599,3000))
