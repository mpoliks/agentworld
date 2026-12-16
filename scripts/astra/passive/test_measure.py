from itertools import groupby

import numpy as np

from scripts.astra.passive.batch import records
from scripts.astra.passive.measure import paired, recovery


def test_censoring():
    assert recovery(np.ones(160), np.ones(160)) == 20
    assert recovery(np.zeros(160), np.ones(160)) is None
    assert recovery(np.ones(160), np.zeros(160)) is None


def test_identities():
    def key(r):
        return r["seed"], r["case"], r["config"]["maintain"], r["policy"]

    for block in groupby(records(74996, ["base"]), key):
        r = paired(block)
        assert r["replacement_diff"] == 0
        assert r["prior_gain"] - r["remove_net_loss"] == r["lifetime"]
        assert r["remove_loss_area"] >= max(0, r["remove_net_loss"])
        assert r["early_use"] == r["late_use"] == 0
        assert 0 <= r["d_exclusive"] <= 1
