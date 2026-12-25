from scripts.astra.duration.study import TERMS, resell, simulate


def test_expiry_and_fixed_cost():
    for d in TERMS:
        for a in "ABC":
            _, r = simulate(9, d, a, True)
            assert len(set(r["trace"][0][1])) == 4
            for day, paid, _, cash, saved in r["trace"]:
                assert len(paid) == 4
                if day >= 100:
                    assert sum(cash) + sum(saved) == 256 + 8 * day
            assert sum(r["wealth"]) == 232


def test_null():
    for seed in range(5):
        paths = [simulate(seed, d, "A", True)[1] for d in TERMS]
        assert all(r["late"] == paths[0]["late"] for r in paths)
        assert sorted(paths[-1]["early"]) == [0] * 4 + [100] * 4
        assert simulate(seed, 1, "C", True) == simulate(seed, 1, "B", True)


def test_resale():
    owners = [0, 1, 2, 3]
    assert not resell(1, 5, 5, owners, [0] * 8)
    for seed in range(100):
        owners = [0, 1, 2, 3]
        cash = [0] * 4 + [100] * 4
        deals = resell(seed, 5, 5, owners, cash)
        if deals:
            for j, s, b, price in deals:
                assert s == j and owners[j] == b and price == 37 and cash[s] == 37
            assert sum(cash) == 400
            return
    raise AssertionError
