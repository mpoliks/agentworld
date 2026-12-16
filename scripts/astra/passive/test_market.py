from dataclasses import replace

import pytest

from scripts.astra.passive.batch import BASE, load, replay, run
from scripts.astra.passive.market import ARMS, BUYERS, POLICIES, VALUE, N, policy, simulate


@pytest.mark.parametrize("kind", POLICIES)
@pytest.mark.parametrize("maintain", [1, 0])
def test_paths(kind, maintain):
    c = replace(BASE, maintain=maintain)
    paths = {a: list(simulate(74999, c, kind, a)) for a in ARMS}
    ref = paths["retain"]
    assert all(x[:20] == ref[:20] for x in paths.values())
    for arm in ("shock", "port", "remove", "replace"):
        assert ref[:100] == paths[arm][:100]
    assert paths["parity"][:100] == paths["parity_remove"][:100]
    assert paths["continuous"][:80] == ref[:80]
    assert [r["agents"] for r in ref] == [r["agents"] for r in paths["replace"]]
    assert len(paths["shock"][100]["outage"]) == sum(r[0] == "broker" for r in ref[99]["agents"])
    for arm, frames in paths.items():
        state = None
        for t, f in enumerate(frames):
            assert f["available"] == ref[t]["available"]
            assert len(f["agents"]) == BUYERS
            for i, (
                route,
                seller,
                start,
                saved,
                new,
                lost,
                end,
                cost,
                sale,
                fee,
                welfare,
                history,
                live,
            ) in enumerate(f["agents"]):
                if state:
                    expect = set(state[i][6])
                    if arm == "port" and t == 100:
                        expect.update(state[i][11])
                    assert expect == set(start)
                assert set(saved) <= set(start)
                assert not set(saved) & set(lost)
                assert set(end) == (set(start) - set(lost)) | ({new} if new is not None else set())
                assert len(end) <= N
                assert (sale, fee) == (2 * int(route != "idle"), c.fee * int(route == "broker"))
                assert welfare == VALUE * int(seller is not None) - cost
                if route == "direct":
                    assert seller in start and seller in saved
                if route == "broker":
                    assert f["operator"] is not None
            state = f["agents"]


def test_no_automatic_loss():
    for frame in simulate(74998, replace(BASE, lapse=0), "rational", "continuous"):
        assert all(not a[5] for a in frame["agents"])


def test_free_retention():
    for k in range(N + 1):
        for h in (-1, 0, 3):
            assert all(
                a[1] == k
                for (n, d, b), a in policy(replace(BASE, maintain=0), h, "rational").items()
                if n == k
            )


def test_archive(tmp_path):
    folder = tmp_path / "test"
    run(folder, [74997], ["base"])
    rec = next(load(folder))
    replay(rec)
    rec["frames"][0]["t"] = 17
    with pytest.raises(ValueError):
        replay(rec)
    with pytest.raises(FileExistsError):
        run(folder, [74997], ["base"])
