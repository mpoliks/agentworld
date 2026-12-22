import pytest

from scripts.swarm.factory_v2 import pilot
from scripts.swarm.factory_v2.stage2 import END2, run_seed, scripted
from scripts.swarm.factory_v2.stage3 import STAGE3
from scripts.swarm.factory_v2.study import write_plan


def test_pilot_is_the_stage3_control_arm_at_full_horizon():
    spec = pilot.plan("qwen4", [435])
    assert pilot.ARMS == (STAGE3[0],) and STAGE3[0].name == "control"
    assert (spec["end"], spec["planned_unique_rounds_per_seed"]) == (51, 51)
    assert spec["label"] == "exploratory" and spec["criteria"] == pilot.CRITERIA


def test_both_criteria_are_needed():
    def post(made, joint):
        return {"units_made": made, "joint_builds": joint}

    assert pilot.verdict({1: post(5, 0), 2: post(3, 1)})["usable"]
    assert not pilot.verdict({1: post(5, 0), 2: post(3, 0)})["usable"]
    assert not pilot.verdict({1: post(5, 2), 2: post(0, 0)})["usable"]


@pytest.mark.parametrize(("policy", "expected"), [("compact", "USABLE"), ("idle", "NOT USABLE")])
def test_scripted_policies_land_on_the_right_side(tmp_path, policy, expected):
    write_plan(tmp_path, pilot.plan("fixture", [1]))
    run_seed(tmp_path, 1, lambda arm: scripted(policy), {"script": policy}, pilot.ARMS, END2, log=lambda s: None)  # fmt: skip
    assert pilot.report(tmp_path).splitlines()[-1].startswith(expected)


def test_no_reading_before_every_seed_finishes(tmp_path):
    write_plan(tmp_path, pilot.plan("fixture", [1, 2]))
    with pytest.raises(SystemExit):
        pilot.report(tmp_path)
