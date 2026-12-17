from scripts.swarm.factory_v2.metrics4 import renewal
from scripts.swarm.factory_v2.stage4 import cases, check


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
