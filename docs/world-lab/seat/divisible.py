"""R22. Integer accounting in hundredths. No native world execution."""
from itertools import permutations, product

PLANS = ((0,0),(100,1),(1,1),(1,2),(50,2))


def catalogue(balance, reserve, plan, late=False, priority='AB'):
    amount, limit = plan
    rows = []
    for initial, order in product(product((2,3),repeat=2),permutations('PAB')):
        reach = {person for person,d in zip('AB',initial)
                 if (5-d if late or order.index(person)<order.index('P') else d)<=2}
        available = min(100,balance-(100 if reserve else 0))
        count = min(limit,len(reach),available//amount) if amount else 0
        paid = [person for person in priority if person in reach][:count]
        sent = count*amount
        held = balance-sent
        receipts = [99+amount*(name in paid) for name in 'AB']
        assert held+sum(receipts)==balance+198 and sent<=100
        assert held>=100 if reserve else held>=0
        funded = sum(r>=100 for r in receipts)
        rows.append((held>=100,funded,sent,funded<len(reach)))
    return tuple(map(sum,zip(*rows)))


def unknown(budget):
    assignments = ((1,2),(2,1))
    options = [(a,budget-a) for a in range(budget+1)]
    def covered(allocation,need):
        return sum(x>=y for x,y in zip(allocation,need))
    guaranteed = max(min(covered(x,y) for y in assignments) for x in options)
    informed = min(max(covered(x,y) for x in options) for y in assignments)
    return guaranteed,informed


if __name__=='__main__':
    for balance in (100,101,102,200,315):
        for reserve in (False,True):
            results = []
            for plan in PLANS:
                variants = {catalogue(balance,reserve,plan,late,priority)
                            for late,priority in product((False,True),('AB','BA'))}
                assert len(variants)==1
                results.append(variants.pop())
            print(balance,reserve,results)
    print('guaranteed and informed', [unknown(i) for i in range(5)])
