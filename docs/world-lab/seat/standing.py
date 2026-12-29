"""R16. Integer bookkeeping only. No submitted programs or world execution."""
from collections import Counter
from itertools import product
from fractions import Fraction

PLACE, RUN, UNIT = 100, 15, 100


def service(calendar, cap=UNIT, revoke=None, available=2000):
    # available is payer energy after placement and prepayment.
    store = RUN * len(calendar)
    initial = available + PLACE + store
    received = burned = machine = failed = 0
    burned += PLACE
    # Declining permission requires no grant. A positive grant is one action.
    player = 2 + int(cap > 0)
    for day, due in enumerate(calendar, 1):
        if day == revoke:
            cap = 0
            player += 1
        if store < RUN:
            break
        store -= RUN
        burned += RUN
        # Fixed pair of instructions from one snapshot. No feedback between them.
        if due and cap >= UNIT:
            machine += 2
            if available >= UNIT:
                available -= UNIT
                store += UNIT
            else:
                failed += 1
            if store >= UNIT:
                store -= UNIT
                received += UNIT
        assert min(store, received, available) >= 0
        assert initial == available + store + received + burned
    return player, machine, burned, received, store, failed


def direct(calendar, advance=False):
    count = sum(calendar)
    return (int(count>0) if advance else count, 0, 0, count*UNIT)


if __name__ == '__main__':
    counts = Counter()
    for days in product((0,1), repeat=7):
        n = sum(days)
        p,m,b,r,s,f = service(days)
        manual = direct(days)
        scheduled = direct(days)
        advance = direct(days,True)
        assert manual == scheduled == (n,0,0,r)
        assert advance == (int(n>0),0,0,r)
        assert (p,m,b,r,s,f)==(3,2*n,205,100*n,0,0)
        counts[n]+=1
    print(sorted(counts.items()))
    print('fewer player commands',sum(counts[k] for k in range(4,8)))
    print('threshold in energy', [Fraction(205,100*(k-3)) for k in range(4,8)])
    weekly = [1]*7
    for limit in (0,99):
        assert service(weekly,cap=limit)[1:4]==(0,205,0)
    assert service(weekly,revoke=4)==(4,6,205,300,0,0)
    # Duplicate input flags are treated as one due day by the rule.
    assert service([2]+[0]*6)==service([1]+[0]*6)
    for n in (7,8):
        out = service([1]+[0]*(n-1),available=0)
        print(n,out)
        assert out[-1]==1 and out[3]==(100 if n==8 else 0)
