from scripts.swarm.native.whole_ties import old_share


def give(day, by, to):
    return {"day": day, "kind": "give", "by": by, "to": to}


def test_only_gifts_between_beings_count_and_only_the_same_giver_to_the_same_receiver_is_old():
    log = [give(20, "A", "C"), give(21, "A", "B"), give(40, "B", "C"), give(41, "A", "B"), give(41, "A", "C"), give(50, "B", "A"),
           give(60, "B", ["C", "A"]), give(60, "A", "program 2"), give(60, "program 2", "A"), give(61, "A", "B")]  # fmt: skip
    assert old_share(log, {"A", "B", "C"}) == (2, 5)
    assert old_share(log, {"A", "B", "C"}, without="A") == (1, 3)
