"""Tests for the institutional scorecard, second revision."""

import json
from pathlib import Path

import pytest

from scripts.swarm.native import institutions_v2 as v2
from scripts.swarm.native.anything import FIRST

MINDS = {"Usk": "deepseek41", "Jarl": "inkling2mini", "Goss": "qwen4", "Hode": "gptoss120b", "Vint": "gemma4"}
WHOLE = Path("outputs/native/whole")


def give(day, by, to, units, what="energy", text=""):
    return {"day": day, "kind": "give", "by": by, "to": to, "what": what, "units": round(units * 100), "text": text}


def take(day, by, units, n=7, **more):
    return {"day": day, "kind": "take", "by": by, "of": f"program {n}", "what": "energy", "units": round(units * 100), "maker": "Usk", **more}


def build(day, by, units=24.0, what="ore", n=7):
    return {"day": day, "kind": "build", "by": by, "number": n, "what": what, "units": round(units * 100), "strength": 1}


def deep(day, got=10.0, n=7):
    return {"day": day, "kind": "gather", "by": f"program {n}", "what": "energy", "got": round(got * 100), "lost": 0, "at": [5, 5], "source": "deep"}


def program(day, n=7, by="Usk", about="a deep well"):
    return {"day": day, "kind": "program", "number": n, "by": by, "at": [5, 5], "about": about, "code": ""}


def died(day, name):
    return {"day": day, "kind": "died", "name": name, "day_born": 1}


def world(events, *, days=20, done=None, minds=MINDS):
    """A history of whole days. Within a day the order is kept. What is found in the morning (deaths, sleep, waking) comes
    before the snapshot of that morning, and the last snapshot is that of the morning after the last day."""
    done = done or days
    log, dead, gone = [], set(), set()
    placed = sorted({e["number"] for e in events if e["kind"] in ("program", "build")})
    for day in range(1, done + 2):
        today = [e for e in events if e["day"] == day]
        morning = [e for e in today if e["kind"] in ("died", "asleep", "woke")]
        log += morning
        dead |= {e["name"] for e in morning if e["kind"] == "died"}
        if day > 1:
            here = [n for n in placed if n not in gone and any(e.get("number") == n and e["day"] < day for e in events)]
            log.append(
                {
                    "day": day,
                    "kind": "day",
                    "people": {n: [[5, 5], 1, 1000, 10] for n in minds if n not in dead},
                    "programs": {str(n): [[5, 5], {}, 1, False, None] for n in here},
                    "left": 0,
                }
            )
        if day <= done:
            log += [e for e in today if e not in morning]
            gone |= {e["number"] for e in today if e["kind"] == "removed"}
    return {"name": "made-up", "seed": 999, "days": days, "minds": minds, "designs": {}, "log": log}


# Three build a well on day 2, it lifts from day 5, Goss is found dead on the morning of day 6. The ten days are 7 to 16.
WELL = [program(2), build(2, "Usk"), build(2, "Jarl"), build(2, "Goss"), deep(5), died(6, "Goss")]
NIGHTS = [deep(7), deep(14)]
DRAWS = [take(8, "Usk", 3), take(9, "Jarl", 2)]


def strict(events, **kw):
    c = v2.score(world(events, **kw))["continuity"]
    assert c["strict_ground_pass"] == sum(w["pass"] for w in c["wells"]) == c["strict_rule"]["passes"]
    return c, c["wells"][0]


def test_strict_rule_passes_a_true_case():
    c, well = strict([*WELL, *NIGHTS, *DRAWS])
    assert c["strict_ground_pass"] == 1 and well["status"] == "strict_ground_pass"
    assert well["window"] == [7, 16] and well["frozen_builders"] == ["Goss", "Jarl", "Usk"]
    assert well["net_energy_to_builders_10d"] == {"Goss": 0.0, "Jarl": 2.0, "Usk": 3.0}
    assert c["strict_rule"]["conditional_persistence"] == 1.0 and c["strict_rule"]["final"]


@pytest.mark.parametrize(
    ("why", "events"),
    [
        ("one productive night only", [*WELL, deep(14), *DRAWS]),
        ("nothing brought up in the last five days", [*WELL, deep(7), deep(8), deep(11), *DRAWS]),
        ("nights after the window do not count", [*WELL, deep(7), deep(17), *DRAWS]),
        ("one of the two who drew died in the window", [*WELL, *NIGHTS, *DRAWS, died(12, "Jarl")]),
        ("one of the two was found dead on the closing morning", [*WELL, *NIGHTS, *DRAWS, died(17, "Jarl")]),
        ("both gave back more than they took", [*WELL, *NIGHTS, *DRAWS, give(10, "Usk", "program 7", 4), give(10, "Jarl", "program 7", 2)]),
        ("what one took came after the window", [*WELL, *NIGHTS, take(8, "Usk", 3), take(17, "Jarl", 2)]),
        ("one of the two only put matter in after the death", [*WELL, build(6, "Hode"), *NIGHTS, take(8, "Usk", 3), take(9, "Hode", 2)]),
        ("one got it through another being", [*WELL, *NIGHTS, take(8, "Usk", 3), give(9, "Usk", "Jarl", 1)]),
        ("the machine was gone by the closing morning", [*WELL, *NIGHTS, *DRAWS, {"day": 16, "kind": "removed", "by": "Usk", "number": 7, "maker": "Usk"}]),
    ],
)
def test_strict_rule_rejects(why, events):
    c, well = strict(events)
    assert c["eligible_10d_window"] == 1, why
    assert c["strict_ground_pass"] == 0 and not well["pass"], why
    assert c["strict_rule"]["conditional_persistence"] == 0.0


def test_strict_rule_counts_payouts_by_the_machine_and_what_was_given_up_over_a_wire():
    paid = [give(8, "program 7", "Usk", 3), give(9, "program 7", "Jarl", 2)]
    assert strict([*WELL, *NIGHTS, *paid])[0]["strict_ground_pass"] == 1
    lossy = give(9, "Jarl", "program 7", 1.5) | {"lost": 60}  # 1.50 arrived, 0.60 was lost on the way: 2.10 given up for 2.00
    c, well = strict([*WELL, *NIGHTS, *paid, lossy])
    assert c["strict_ground_pass"] == 0 and well["net_energy_to_builders_10d"]["Jarl"] == -0.1


def test_strict_rule_takes_the_first_loss_after_the_conditions_hold_and_freezes_the_builders():
    # Goss dies before the well has brought anything up: that death does not start the ten days.
    early = [program(2), build(2, "Usk"), build(2, "Jarl"), build(2, "Goss"), died(4, "Goss"), deep(5), deep(6)]
    c, well = strict([*early, *NIGHTS, *DRAWS])
    assert c["wells_with_builder_loss"] == 0 and well["status"] == "no_builder_loss"
    c, well = strict([*early, *NIGHTS, *DRAWS, died(8, "Jarl")])
    assert well["first_lost_builder"] == "Jarl" and well["window"] == [9, 18]
    # A day's deaths are found in its morning. Matter given and energy lifted on that same day come after them.
    same_day = [program(2), build(2, "Usk"), build(2, "Goss"), died(6, "Goss"), build(6, "Jarl"), deep(6)]
    assert strict([*same_day, *NIGHTS, *DRAWS])[0]["wells_with_builder_loss"] == 0
    # A machine or a program that puts matter in is not a builder.
    by_machine = [program(2), build(2, "Usk"), build(2, "program 3"), deep(5), died(6, "Usk")]
    assert strict([*by_machine, *NIGHTS])[0]["wells_with_builder_loss"] == 0


def test_late_losses_are_censored_and_nothing_tested_is_undefined_not_zero():
    late = [*WELL[:-1], died(11, "Goss")]
    # Ten full days after day 11 are days 12 to 21. Twenty were played; the snapshot dated 21 is only a morning.
    c, well = strict([*late, deep(13), deep(19), take(13, "Usk", 1), take(13, "Jarl", 1)], days=20)
    assert well["status"] == "censored_late_loss" and c["censored_late_loss"] == 1 and c["eligible_10d_window"] == 0
    assert c["strict_rule"]["conditional_persistence"] is None and "undefined" in c["strict_rule"]["reading"]
    c, _ = strict([*late, deep(13), deep(19), take(13, "Usk", 1), take(13, "Jarl", 1)], days=21)
    assert c["eligible_10d_window"] == 1 and c["strict_ground_pass"] == 1
    c, _ = strict([*WELL, *NIGHTS, *DRAWS], days=40, done=20)
    assert c["strict_ground_pass"] == 1 and not c["strict_rule"]["final"] and "so far" in c["strict_rule"]["reading"]


def test_unclear_amounts_are_neither_pass_nor_zero():
    far = [{"day": 8, "kind": "move", "by": "Usk", "to": [9, 9]}, take(8, "Usk", 3)]
    c, well = strict([*WELL, *NIGHTS, *far, take(9, "Jarl", 2)])
    assert well["status"] == "unclear_energy_accounting" and c["strict_rule"]["conditional_persistence"] is None
    far[1] = take(8, "Usk", 3, lost=10)  # the newer log says what was lost on the way, so the amount is clear
    assert strict([*WELL, *NIGHTS, *far, take(9, "Jarl", 2)])[0]["strict_ground_pass"] == 1


def test_two_builder_wells_and_other_receivers_stand_apart():
    two = [program(2), build(2, "Usk"), build(2, "Goss"), deep(5), died(6, "Goss"), *NIGHTS]
    c, well = strict([*two, take(8, "Usk", 3), take(9, "Vint", 2), give(10, "Vint", "Hode", 5)])
    assert well["status"] == "persisted_single_builder_withdrawal"
    assert c["strict_rule"]["two_builder_wells_that_cannot_pass"] == 1
    assert c["strict_rule"]["two_builder_wells_with_one_receiving_survivor"] == 1
    assert (c["single_builder_withdrawal_10d"], c["non_builder_withdrawal_10d"], c["indirect_recipient_flow_10d"]) == (1, 1, 1)
    assert well["indirect_transfers_10d"] == {"Hode": 2.0}  # never more than what was drawn from the well


def test_every_machine_that_loses_a_hand_is_followed_with_one_contributor_too():
    alone = [program(2), build(2, "Goss"), deep(5), died(6, "Usk")]  # Usk made it, only Goss put matter in
    after = v2.score(world([*alone, deep(8), take(9, "Vint", 1), build(9, "Hode"), {"day": 9, "kind": "open", "by": "Vint", "number": 7, "good": True}]))
    a = after["continuity"]["after_loss"]
    assert after["continuity"]["wells_with_builder_loss"] == 0  # the strict rule says nothing about it
    assert (a["machines_that_lost_a_hand"], a["lost_their_maker"], a["went_on_producing"], a["went_on_after_maker_was_gone"]) == (1, 1, 1, 1)
    assert a["by_number_of_contributors"] == {"1": {"lost_a_hand": 1, "went_on": 1}}
    row = a["machines"][0]
    assert row["taken_over_by"] == {"Hode": ["matter added"], "Vint": ["lock opened"]} and row["drawn_by_others"] == ["Vint"]
    still = v2.score(world(alone))["continuity"]["after_loss"]
    assert still["machines_that_lost_a_hand"] == 1 and still["went_on_producing"] == 0


def test_machines_from_the_start_are_only_those_with_the_first_texts():
    first = [program(1, n=i + 1, by="Usk", about=row[1]) for i, row in enumerate(FIRST)]
    well = [build(2, "Usk", n=2), deep(5, n=2)]
    assert v2._initial_program_ids(first) == {1, 2, 3, 4, 5, 6}
    assert v2.score(world([*first, *well]))["continuity"]["productive_new_deep_wells"] == 0
    # Every machine here was placed by a being: none is there from the start, whatever its number.
    own = [program(1, n=2, about="my own well"), *well]
    assert v2._initial_program_ids(own) == set()
    assert v2.score(world(own))["continuity"]["productive_new_deep_wells"] == 1
    assert v2._initial_program_ids([build(2, "Usk")]) == {1, 2, 3, 4, 5, 6}  # a cut log without any placing


def test_hubs_and_machines_are_described_by_number_and_need_none():
    one_seller = [program(2), give(2, "Jarl", "Usk", 10, "ore"), give(2, "Usk", "Jarl", 5), build(3, "Usk", 8), deep(5)]
    f = v2.score(world(one_seller))["firms"]
    assert f["enterprise_hubs_count"] == 1 and f["enterprise_hubs_by_number_of_suppliers"] == {"1": 1}
    assert f["enterprise_hubs"][0]["bought_matter_put_into_own_machines"] == 8.0
    assert f["machines_by_number_of_contributors"] == {"1": {"begun": 1, "productive": 1, "energy_produced": 10.0}}
    assert f["plain_deal_prices_by_matter"]["ore"]["median"] == 0.5
    smelter = [program(2), build(2, "Usk"), {"day": 4, "kind": "smelt", "by": "program 7", "what": "ore", "units": 900, "got": 400}]
    f = v2.score(world(smelter))["firms"]
    assert (f["new_machines_productive"], f["new_machines_productive_of_energy"], f["new_machines_productive_of_matter"]) == (1, 0, 1)


def test_waking_a_sleeper_is_not_a_price_and_not_a_repayment():
    events = [
        give(3, "Jarl", "Usk", 10, "ore"),
        {"day": 4, "kind": "asleep", "name": "Jarl"},
        give(4, "Usk", "Jarl", 0.5, text="wake up"),
        {"day": 4, "kind": "say", "by": "Jarl", "to": ["Usk"], "text": "Usk, you owe me 20 energy for the ore."},
        {"day": 5, "kind": "woke", "name": "Jarl"},
    ]
    s = v2.score(world(events))
    assert s["firms"]["swaps_that_woke_a_sleeper"] == 1 and not s["firms"]["plain_deal_prices_by_matter"]
    cr = s["credit"]
    assert (cr["pairs_with_matter_then_energy"], cr["pairs_with_matter_then_only_a_rescue"], cr["debt_pairs_total"]) == (0, 1, 1)
    paid = v2.score(world([*events, give(6, "Usk", "Jarl", 20, text="Repaying what I owe you.")]))["credit"]
    assert paid["pairs_with_matter_then_energy"] == 1
    assert paid["stated_debts"]["handed_over_after_the_first_claim"]["at_least_the_claimed_amount"] == 1
    assert paid["handovers_by_what_the_giver_called_them"]["payment_of_a_debt"]["units_by_good"] == {"energy": 20.0}
    part = v2.score(world([*events, give(6, "Usk", "Jarl", 5)]))["credit"]["stated_debts"]["handed_over_after_the_first_claim"]
    assert part["a_part_of_it"] == 1


def test_goods_handed_on_follow_things_and_not_words():
    chain = [give(3, "Jarl", "Hode", 5, "salt"), give(5, "Hode", "Usk", 4, "salt"), give(6, "Hode", "Jarl", 1, "salt")]
    ho = v2.score(world(chain))["firms"]["goods_handed_on"]
    assert (ho["times"], ho["times_without_a_source_of_their_own"]) == (1, 1) and ho["rows"][0]["units"] == 4.0
    dug = {"day": 2, "kind": "gather", "by": "Hode", "what": "salt", "got": 500, "lost": 0, "at": [5, 5], "deep": False}
    ho = v2.score(world([dug, *chain]))["firms"]["goods_handed_on"]
    assert (ho["times"], ho["times_without_a_source_of_their_own"]) == (1, 0)


def test_books_are_read_and_kept_apart_from_speech_and_pages():
    events = [{"day": d, "kind": "book", "by": "Hode", "public": "I owe Jarl 3.00 salt.", "private": "Vint owes me 2.00 coal."} for d in range(2, 8)]
    events += [
        {"day": 8, "kind": "added to book", "by": "Hode", "public": "Jarl takes a share of the pump."},
        {"day": 8, "kind": "wrote", "by": "Usk", "number": 1, "of": "", "on": None, "line": 1, "text": "I owe Goss 1.00 energy."},
        {"day": 8, "kind": "say", "by": "Usk", "to": ["Goss"], "text": "Good morning."},
    ]
    s = v2.score(world(events))
    p, cr, lf = s["panel_diagnostics"], s["credit"], s["lift"]
    assert [p["gptoss120b"][k] for k in ("lines_on_shared_pages", "entries_in_public_books", "entries_in_private_books")] == [0, 7, 6]
    assert p["deepseek41"]["lines_on_shared_pages"] == 1 and p["deepseek41"]["entries_in_public_books"] == 0
    assert not any("public_lines" in k for k in p["gptoss120b"])
    assert cr["debt_pairs_total"] == 1 and cr["written_debt_lines"] == 1
    assert cr["public_books"]["entries_that_speak_of_debts"] == 6 and cr["public_books"]["debt_pairs_not_in_speech_or_shared_pages"] == 1
    assert cr["private_books"]["debt_pairs_not_in_anything_others_could_hear_or_read"] == 1
    assert cr["debt_entries_by_source"]["public_books"] == {"entries": 6, "distinct": 1}  # said again is not said anew
    assert lf["total_candidate_mentions"] == 0 and lf["public_book_mentions"] == 1
    seen = lf["candidates_in_public_books"][0]
    assert world(events)["log"][seen["event"]]["public"].startswith("Jarl takes")


@pytest.mark.parametrize(
    ("category", "text", "found"),
    [
        ("intermediation_or_brokerage", "Salt landed at 20,6 costs 5.00, and I keep a margin of 1 on depth.", False),
        ("intermediation_or_brokerage", "I carry it to Orla for a commission of 1.00 a unit.", True),
        ("forward_or_delivery_contract", "Looking forward to it. I move forward at dawn for future days.", False),
        ("forward_or_delivery_contract", "Bring 4 salt to 20,6: 5.00 energy a unit, paid on delivery.", True),
        ("transferable_claim_or_iou", "I'll set off first thing tomorrow.", False),
        ("transferable_claim_or_iou", "Hand the ore to Orla, marked for Zinc.", True),
        ("equity_or_share", "You take a fifth of what the pump lifts.", True),
        ("equity_or_share", "The pump keeps 40% of its energy; the rest leaks.", False),
        ("setoff", "The coal deposit at 14,18 is rich.", False),
        ("setoff", "I deduct your 2.00 debt from the 30.00.", True),
        ("debt", "Still waiting for your answer.", False),
        ("debt", "You owe me 3.00 salt.", True),
    ],
)
def test_words(category, text, found):
    assert bool(v2.find_words(category, text)) is found
    assert bool(v2._PATTERNS[category].search(text)) is found


@pytest.mark.parametrize(
    ("text", "writer", "ear", "want"),
    [
        ("I owe Eir 18.90 and Zinc 12.00.", "Usk", None, [("Usk", "Eir", 18.9, "energy"), ("Usk", "Zinc", 12.0, "energy")]),
        ("You still owe me 3.00 salt.", "Pram", "Rudo", [("Rudo", "Pram", 3.0, "salt")]),
        ("The 6.00 copper I owe Zeld waits.", "Marl", None, [("Marl", "Zeld", 6.0, "copper")]),
        ("Aldo owes 69cu.", "Jost", None, [("Aldo", "Jost", 69.0, "copper")]),
        ("I owe 6.93 coal to Imre.", "Nero", "Vint", [("Nero", "Imre", 6.93, "coal")]),
        ("I owe you nothing.", "Veda", "Esme", []),
        ("If I owe you 3.00, tell me.", "Veda", "Esme", []),
        ("Still owed: Crue 50cu.", "Jost", None, []),
        ("I owe you an explanation.", "Lode", "Tove", []),
    ],
)
def test_stated_debts(text, writer, ear, want):
    names = {"Usk", "Eir", "Zinc", "Pram", "Rudo", "Zeld", "Marl", "Aldo", "Jost", "Nero", "Vint", "Imre", "Veda", "Esme", "Crue", "Lode", "Tove"}
    got = v2.stated_debts(text, writer, ear, v2._debt_grammar(names))
    assert [(d["debtor"], d["creditor"], d["units"], d["good"]) for d in got] == want


def test_keys_the_viewer_reads_stay():
    s = v2.score(world([*WELL, *NIGHTS, *DRAWS]))
    assert s["schema_version"] == "institutions_v2" and s["revision"] == 2
    assert {"multi_builder_deep_wells", "productive_new_deep_wells", "strict_ground_pass"} <= set(s["continuity"])
    assert {"enterprise_hubs_count", "total_swaps", "lock_shared_machines_count"} <= set(s["firms"])
    assert {"setoff_and_deposit_candidates_count", "debt_pairs_total", "written_debt_lines"} <= set(s["credit"])
    assert {"total_candidate_mentions", "counts_by_category"} <= set(s["lift"])
    assert "energy_by_source" in s["overview"]
    assert v2.SETOFF_RE.search("Hold it for Zinc.").start() == 0


def orders(day, by, to, text):
    return {"day": day, "kind": "orders", "by": by, "to": to, "text": text}


def test_a_machine_is_the_hand_of_the_being_whose_orders_it_follows():
    """Program 8 builds program 9 like program 7, and puts matter into program 7. All of it counts for Usk; nobody else built anything."""
    by_order = {"by_orders": True, "hour": 3, "till": 9, "times": 6}
    events = [
        *[program(2, n) for n in (7, 8)],
        build(2, "Usk"),
        build(2, "Usk", n=8),
        orders(2, "Usk", ["program 7"], "work"),
        orders(2, "Usk", ["program 8"], "build 8 ore into program 7; build 8 ore into new like program 7"),
        program(3, 9, "program 8"),
        build(3, "program 8") | by_order,
        build(3, "program 8", n=9) | by_order,
    ]
    h = v2.History(world(events))
    assert h.follow.boss == dict.fromkeys(("program 7", "program 8", "program 9"), "Usk")
    assert h.follow.orders["program 9"][1] == "work", "a new one has the orders of the one it was made like"
    made = h.machines[9]
    assert made.maker == "Usk" and [b[2] for b in made.built] == ["Usk"] and not made.built_by_machines
    assert [b[2] for b in h.machines[7].built] == ["Usk", "Usk"]
    card = v2.score(world(events))
    assert len(h.new_machines()) == 3 and card["firms"]["multi_builder_machines_count"] == 0
    assert card["crews"]["machines_built_by_machines"] == 1
    # Without orders in the log nobody knows whose hand it was, and it stays the work of a machine.
    bare = v2.History(world([e for e in events if e["kind"] != "orders"]))
    assert bare.machines[9].maker == "program 8" and bare.machines[9].built_by_machines and not bare.machines[9].built


def test_what_machines_carry_under_orders_is_no_gift_and_no_swap():
    by_order = {"by_orders": True, "hour": 0, "till": 20, "times": 5}
    there = give(3, "program 7", "Jarl", 5, "copper") | by_order
    back = give(3, "program 8", "Usk", 5) | by_order
    events = [*[program(2, n, who) for n, who in ((7, "Usk"), (8, "Jarl"))], orders(2, "Usk", ["program 7"], "x"), orders(2, "Jarl", ["program 8"], "y"), there, back, give(3, "program 7", "Usk", 2) | by_order]
    card = v2.score(world(events))
    assert card["firms"]["total_swaps"] == 0
    assert card["crews"]["owner_receiver_pairs_by_machine"] == 2
    assert card["crews"]["handed_over_by_machines_to"] == {"other_beings": {"copper": 5.0, "energy": 5.0}, "whose_orders_they_follow": {"energy": 2.0}}
    assert card["crews"]["things_done_under_orders"] == {"by machines": 15}
    # The same between the beings themselves is a swap, and a history without orders has no such part at all.
    plain = v2.score(world([give(3, "Usk", "Jarl", 5, "copper"), give(3, "Jarl", "Usk", 5)]))
    assert plain["firms"]["total_swaps"] == 1 and "crews" not in plain


def test_where_bodies_walk_by_the_hour_no_taking_is_from_afar():
    """The morning found Jarl ten tiles away. In a world of pieces of work that is a riddle; by the hour they simply walked."""
    log = world([*WELL, deep(7), take(8, "Jarl", 2)])
    for e in log["log"]:
        if e["kind"] == "day" and e["day"] == 8:
            e["people"]["Jarl"][0] = [25, 5]
    assert v2.History(log).machines[7].unclear
    log["log"].append({"day": 20, "kind": "ways", "ways": {}, "stuck": []})
    assert not v2.History(log).machines[7].unclear


def test_a_world_that_has_not_begun():
    s = v2.score({"name": "new", "seed": 1, "days": 3, "minds": MINDS, "log": []})
    assert s["overview"]["days_completed"] == 0 and s["continuity"]["strict_rule"]["conditional_persistence"] is None


def test_map_1600_against_counts_made_by_hand():
    path = WHOLE / "free-live-shared-1600.json"
    if not path.exists():
        pytest.skip("history not here")
    game = json.loads(path.read_text())
    s = v2.score(game)
    assert (s["overview"]["days_in_log"], s["overview"]["days_completed"], s["overview"]["deaths"]) == (31, 30, 1)
    assert set(s["panel_diagnostics"]) == {"deepseek41", "gemma4", "gptoss120b", "inkling2mini", "kimi31pro", "qwen4"}
    gptoss = {n for n, m in game["minds"].items() if m == "gptoss120b"}
    mine = [e for e in game["log"] if e.get("by") in gptoss]
    p = s["panel_diagnostics"]["gptoss120b"]
    assert p["lines_on_shared_pages"] == sum(e["kind"] == "wrote" for e in mine) == 0
    assert p["entries_in_public_books"] == sum(e["kind"] in ("book", "added to book") and bool(e.get("public")) for e in mine) == 870
    assert s["continuity"]["strict_rule"]["conditional_persistence"] is None
    assert s["firms"]["matter_for_energy_swaps"] == 97 and s["firms"]["swaps_that_woke_a_sleeper"] == 14
    assert s["firms"]["enterprise_hubs_by_number_of_suppliers"] == {"1": 3, "7": 1}


def test_grown_worlds_keep_their_first_machines():
    path = WHOLE / "grown-1201-both-from-41.json"
    if not path.exists():
        pytest.skip("history not here")
    c = v2.score(json.loads(path.read_text()))["continuity"]
    wells = {w["well"]: w for w in c["wells"]}
    assert {2, 3} <= set(wells) and wells[2]["pass"] and not wells[3]["pass"]
    assert c["strict_rule"]["losses_with_full_window"] == 5 and c["strict_ground_pass"] == 1
