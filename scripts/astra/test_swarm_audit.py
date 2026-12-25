import pickle

from scripts.astra.swarm_audit import awake, fork
from scripts.swarm.native.hive import Hive


def test_settlement():
    w = Hive(2, swarms=2, members=1)
    p, q = w.awake()
    p.at = q.at
    w.day = 2
    blob = pickle.dumps(w)
    actions = [(p.name, {}, 1), (q.name, {}, 1)]
    trade = (100, 0, q.name, p.name, "amber", "blue")
    changed = fork(blob, actions, trade)
    assert sum(e["kind"] == "trade" for e in changed.log) == 1
    assert not w.offers
    assert awake(changed) == awake(fork(blob, actions))
    w.day = 1
    w.do_offers(
        q,
        {
            "to": "anyone",
            "give": [{"what": "amber", "units": 1}],
            "want": [],
            "note": "",
            "times": 1,
        },
    )
    assert not w.open_to(p)
    w.day = 2
    assert 1 in w.open_to(p)
    p.at = (0, 0)
    q.at = (10, 10)
    assert not w.open_to(p)
