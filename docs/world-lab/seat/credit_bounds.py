"""R7. Existing synthetic openings and arithmetic only. Units are hundredths."""
from participant import Week
from scripts.swarm.native.sandbox import E, LIVE, PAGE, PAGE_COST, SEE, STEP, GATHER, FULL, FAR

if __name__=='__main__':
    d=Week(two_days=True)
    for inherited in (False,True):
        d.start(inherited)
        g=d.day.game
        w=g.w
        assert len(g.views)==8 and not (w.programs or w.designs or w.ground)
        assert all(not p.memory and not (set(p.has)-{E}) for p in w.people.values())
        assert len('new_direct_note')<=PAGE
        reach=max(w.size//2,SEE)
        assert reach<=FAR
        collect_cost=max(3*GATHER,reach*STEP+2*GATHER)
        spend=LIVE+PAGE_COST+max(100,collect_cost)
        minimum=min(p.has[E] for p in w.people.values())
        bound=minimum-7*spend
        assert bound>0
        print(w.day,'minimum',minimum,'daily ceiling',spend,'floor',bound,
              'first seat floor',w.people[g.name].has[E]-7*spend)
    # Constructed two-site inequality. No map selected or simulated.
    assert 4500-5*FULL>=3000 and 19<GATHER<=119
    net=FULL-GATHER
    principal=100
    lower=principal+net+1
    upper=principal+5*net-2*LIVE-1
    repayment=400
    assert lower<=repayment<=upper
    lender=principal+net
    print('strict repayment',lower,upper,'chosen',repayment)
    print('gains vs no funding',repayment-lender,5*net+principal-2*LIVE-repayment)
    print('gift minus loan for pair',net)
