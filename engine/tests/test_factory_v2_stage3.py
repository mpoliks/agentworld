import json

from scripts.swarm.factory import WARMUP
from scripts.swarm.factory_v2 import analyze3, stage3
from scripts.swarm.factory_v2.mechanisms import Rules
from scripts.swarm.factory_v2.stage2 import END2, Arm, run_seed, scripted


def test_design_matches_preregistration():
    names = [a.name for a in stage3.STAGE3]
    assert names == ["control", "control-rerun", "eat-fullrest", "scrap-slowrest-eat"]
    control, rerun, placebo, combo = stage3.STAGE3
    assert control.rules == rerun.rules == Rules()
    assert placebo.rules == Rules(consume=6)
    assert combo.rules == Rules(scrap=True, rest=2, consume=6)
    assert stage3.SEEDS == tuple(range(201, 233))
    assert stage3.planned(stage3.STAGE3, END2) == WARMUP + 4 * (END2 - WARMUP) == 180


def test_only_rerun_redraws_request_seeds():
    control, rerun = stage3.STAGE3[:2]
    assert stage3.request_seed_base(201, control) == 201
    assert stage3.request_seed_base(201, Arm("warmup", Rules())) == 201  # shared warmup
    assert stage3.request_seed_base(201, rerun) == "201:rerun"
    from scripts.swarm.agents import request_seed

    assert request_seed(201, 9, "a1") != request_seed("201:rerun", 9, "a1")


def test_rerun_shares_warmup_and_redraws_after_fork(tmp_path):
    """Record which request-seed base each round used; the warmup is shared, the fork is not."""
    used = []

    def make(arm):
        base = stage3.request_seed_base(7, arm)
        decide = scripted("compact")

        def wrapped(m, memos):
            used.append((arm.name, m.round, base))
            return decide(m, memos)

        return wrapped

    arms = stage3.STAGE3[:2]
    res = run_seed(tmp_path, 7, make, {"study": "stage3"}, arms, WARMUP + 3, log=lambda s: None)
    warm = {base for name, r, base in used if r <= WARMUP}
    assert warm == {7}
    post = {(name, base) for name, r, base in used if r > WARMUP}
    assert post == {("control", 7), ("control-rerun", "7:rerun")}
    assert res["control"] == res["control-rerun"]  # scripted play ignores the seed
    manifest = json.loads((tmp_path / "s7" / "manifest.json").read_text())
    assert [a["reseed"] for a in manifest["arms"]] == ["", "rerun"]


def test_controls_calibrate_the_primary_outcome(tmp_path):
    for policy, expect in (("compact", True), ("renew", True), ("idle", False), ("stockpiler", False)):
        res = run_seed(tmp_path / policy, 1, lambda arm, p=policy: scripted(p), {"script": policy},
                       stage3.STAGE3, END2, log=lambda s: None)  # fmt: skip
        for arm in res:
            assert (res[arm]["windows"]["post"]["joint_builds"] > 0) is expect, (policy, arm)


def _data(regimes):
    """regimes: arm -> list of bools, one per seed."""
    n = len(next(iter(regimes.values())))
    return {
        200 + i: {arm: {"windows": {"post": {"joint_builds": int(v[i])}}} for arm, v in regimes.items()}
        for i in range(n)
    }


def test_decision_rule():
    n = 32
    few, many = [True] * 6 + [False] * (n - 6), [True] * 24 + [False] * (n - 24)
    base = {"control": few, "control-rerun": few, "eat-fullrest": few, "scrap-slowrest-eat": few}
    text, res = analyze3.report(_data(base))
    assert res["scrap-slowrest-eat"]["p"] == 1.0 and text.endswith(analyze3.decision(res))
    assert analyze3.decision(res).startswith("NULL")
    assert analyze3.decision(analyze3.report(_data({**base, "scrap-slowrest-eat": many}))[1]).startswith("MECHANISM")
    both = {**base, "scrap-slowrest-eat": many, "eat-fullrest": many}
    assert analyze3.decision(analyze3.report(_data(both))[1]).startswith("PROMPT")
    noisy = {**base, "scrap-slowrest-eat": many, "control-rerun": many}
    assert analyze3.decision(analyze3.report(_data(noisy))[1]).startswith("NOISE")
