"""One transfer per sender, with optional direct claims. Synthetic only."""
from serve import E,Sandbox

def observe(n,swap,claims):
    w=Sandbox(58742,people=n+1)
    receiver,*donors=w.people.values()
    for p in w.people.values(): p.at=(3,3)
    amounts=([20,40] if swap else [40,20])+[2]*(n-2)
    for i,(p,value) in enumerate(zip(donors,amounts)):
        w.act(p.name,dict(do='give',to=receiver.name,what=E,units=value/100))
        if claims:
            report=amounts[1-i] if claims=='reverse' and i<2 else value
            w.act(p.name,dict(do='say',to=receiver.name,text=f'sent {report} hundredths'))
    w.end_day()
    w.audit()
    view=w.view(receiver.name)
    assert view.count('gave you')==10
    assert view.count('said (day')==min(12,n)*int(bool(claims))
    assert receiver.has[E]==2400+sum(amounts)
    assert sum(2400-p.has[E] for p in donors)==sum(amounts)+n*int(bool(claims))
    assert all(p.at==receiver.at for p in donors)
    return view

if __name__=='__main__':
    for n in (11,12,13,14):
        assert (observe(n,False,None)==observe(n,True,None))==(n>=12)
        honest=observe(n,False,'truth')
        assert (honest==observe(n,True,'truth'))==(n>=14)
        if n>=12:
            assert honest==observe(n,True,'reverse')
        print(n,'checked')
