from scripts.swarm.factory_v2.analyze4 import decision
from scripts.swarm.factory_v2.metrics4 import WINDOWS, renewal
from scripts.swarm.factory_v2.stage4 import (
    CONTROL,
    PAYOFF,
    RERUN,
    STAGE4,
    calibrate,
    cases,
    check,
    run_screen,
)


def test_renewal_fixtures_reject_activity_without_use():
    assert check() == []


def test_joint_build_alone_is_not_renewal():
    events = next(events for name, events, _expected in cases() if name == "joint")
    assert sum(event["type"] == "build" and len(event["shares"]) > 1 for event in events) == 1
    assert all(window["renewed"] == 0 and window["tooled_fresh"] == 0 for window in renewal(events).values())


def test_pooled_output_is_made_and_used_inside_one_window():
    events = next(events for name, events, _expected in cases() if name == "pooled")
    made = {event["item"]["id"]: event for event in events if event["type"] == "make"}
    builds = {event["machine"]: event for event in events if event["type"] == "build"}
    used = next(event for event in events if event["type"] == "consume" and event["energy"] > 0)
    source = made[used["item"]["id"]]
    build = builds[source["item"]["machine"]]
    assert 31 < source["round"] <= 41 and 31 < used["round"] <= 41
    assert all(31 < made[inp["id"]]["round"] <= 41 for inp in build["inputs"])
    assert renewal(events)["t32-41"]["tooled_fresh"] == 1


def _renewed(counts):
    windows = list(WINDOWS)
    size = len(counts[CONTROL][windows[0]])
    data = {}
    for index in range(size):
        data[301 + index] = {
            arm: {"renewal": {window: {"renewed": counts[arm][window][index]} for window in windows}}
            for arm in counts
        }
    return data


def _arm(early, late):
    return {"t32-41": early, "t42-51": late}


def test_payoff_is_the_only_stage4_change_and_the_screen_separates_it(tmp_path):
    assert [arm.name for arm in STAGE4] == [CONTROL, RERUN, PAYOFF]
    assert STAGE4[0].rules == STAGE4[1].rules
    assert STAGE4[2].rules.rest == 1 and STAGE4[2].rules.consume == 6
    reports = run_screen(tmp_path)
    assert calibrate(reports)


def test_exploratory_rule_requires_both_windows_to_clear_the_rerun():
    base = {CONTROL: _arm([1, 1], [1, 1]), RERUN: _arm([1, 2], [1, 1]), PAYOFF: _arm([4, 5], [4, 5])}
    assert decision(_renewed(base)).startswith("ADVANCE")
    noisy = {CONTROL: _arm([1, 1], [1, 1]), RERUN: _arm([1, 2], [8, 8]), PAYOFF: _arm([4, 5], [4, 5])}
    assert decision(_renewed(noisy)).startswith("STOP")
    flat = {CONTROL: _arm([2, 2], [2, 2]), RERUN: _arm([2, 2], [2, 2]), PAYOFF: _arm([2, 3], [2, 2])}
    assert decision(_renewed(flat)).startswith("STOP")
