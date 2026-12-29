"""R18 exact enumeration. Values are sums over two equiprobable states."""
from collections import Counter
from itertools import product

A = range(3)
POLICIES = list(product(A,repeat=2))
TABLES = list(product([(0,x,y) for x,y in product((-1,0,1),repeat=2)],repeat=2))


def score(table, plan):
    return sum(row[a] for row,a in zip(table,plan,strict=True))


def select(table):
    return tuple(max(A,key=row.__getitem__) for row in table)


def review(owner, proposed, cost, accepted=True):
    direct = select(owner)
    if not accepted:
        return direct,0
    revoke = tuple(row[d]-row[p]>cost for row,d,p in zip(owner,direct,proposed))
    return tuple(d if r else p for d,p,r in zip(direct,proposed,revoke)),sum(revoke)


if __name__=='__main__':
    gaps = Counter()
    veto = Counter()
    for owner in TABLES:
        fixed = max(score(owner,(a,a)) for a in A)
        cancellable = max(sum(max(0,row[a]) for row in owner) for a in A)
        policy = max(POLICIES,key=lambda p:score(owner,p))
        direct = select(owner)
        assert direct==policy
        veto[score(owner,direct)-cancellable]+=1
        gaps[score(owner,direct)-fixed]+=1
    print('twice gain vs fixed',sorted(gaps.items()))
    print('twice gain vs cancellable',sorted(veto.items()))
    assert max(gaps)==2 and max(veto)==1 and sum(gaps.values())==81
    for cost in (None,0,1):
        totals = Counter()
        for owner,agent in product(TABLES,repeat=2):
            direct,proposed = select(owner),select(agent)
            assert review(owner,proposed,0,False)==(direct,0)
            final,n = (proposed,0) if cost is None else review(owner,proposed,cost)
            loss = score(owner,direct)-score(owner,final)+(cost or 0)*n
            gain = score(agent,final)-score(agent,direct)
            assert 0<=loss<=score(owner,direct)-score(owner,proposed) and gain>=0
            totals.update(dict(proposals_changed=int(proposed!=direct),
                               final_changed=int(final!=direct),revoked_states=n,
                               owner_worse=int(loss>0),delegate_better=int(gain>0),
                               both=int(loss>0 and gain>0)))
            totals['max_loss_twice'] = max(totals['max_loss_twice'],loss)
            if cost==0:
                assert loss==0
        print(cost,dict(totals))
