"""Accounting only. Potential boosted uses, without gathering or player decisions."""
from collections import Counter
from types import SimpleNamespace
from serve import Sandbox
from scripts.swarm.native.sandbox import WEAR


def native(n):
    w = SimpleNamespace(used=Counter(), designs={'fixture':dict(helps='gather energy',amount=25)})
    owner = SimpleNamespace(has=Counter(fixture=n))
    uses = 0
    while True:
        amount, name = Sandbox.help(w, owner, 'gather energy')
        if not name:
            break
        assert amount == 25
        Sandbox.wear(w, owner, name)
        uses += 1
        assert uses <= n//WEAR
    assert w.used['fixture'] == uses*WEAR == n-owner.has['fixture']
    return uses


if __name__ == '__main__':
    assert WEAR == 2
    table = [native(n) for n in range(201)]
    assert table == [max(0, 1+(n-100)//2) for n in range(201)]
    for name, f in [('native', table.__getitem__), ('no floor', lambda n: n//WEAR)]:
        counts = [f(n)+f(200-n) for n in range(201)]
        print(name, min(counts), max(counts), counts[100], counts[0])
        assert (min(counts), max(counts)) == ((1, 51) if name=='native' else (99, 100))
        if name == 'native':
            assert [i for i, count in enumerate(counts) if count == 1] == [99, 101]
