"""Unit & invariant tests for Agentic Economy v2 (storage decay, spring depth, P3-Direct relays).

Covers every edge case flagged in docs/research/crews-v2-review.md:
- Fractional carry over 100 nights on 5.01E excess
- Ground loose energy decays (no ground-drop dodge)
- P3-Direct arrival-order reversal ("0.01 salt snipe") + being & machine custody
- Oversupply multi-batch settlement, partial carryover across rotation, zero-payout control
- Dawn-to-dawn conservation audit + RNG isolation across matched arms
- Neutral physical rules wording (zero economic jargon) + factual idle-machine notice
"""

from __future__ import annotations

import re

from scripts.swarm.native.crews import Crews, CrewsGround
from scripts.swarm.native.sandbox import E


def _make_world(seed=5101, **kwargs):
    w = Crews(seed, people=12, **kwargs)
    w.engineer = lambda text, shares: ({k: 0.6 for k in w.jobs if k in text.split()}, "")
    return w


def test_leak_fractional_carry_over_100_nights():
    w = CrewsGround(5101, people=6, leak_rate=0.03, machine_buffer=500, being_buffer=1000)
    w.engineer = lambda text, shares: ({"go": 0.6}, "")
    p = next(iter(w.people.values()))
    w.bring(p, E, 50_000)  # keep being awake for 100 nights
    z = w.stand(p, "cart")
    z.body["iron"] = 2400
    w.made["iron"] += 2400
    w.bring(z, E, 501)  # 5.01E -> 0.01E excess above 5.00E buffer

    for _ in range(100):
        # Refresh machine rust so it stays intact over 100 nights
        if z.mass() < 2000:
            z.body["iron"] += 400
            w.made["iron"] += 400
        w.end_day()
        if z.has[E] == 500:
            break

    assert z.has[E] == 500, "5.01E must leak down to 5.00E via fractional carry within 100 nights"
    # Run 20 more nights: buffer itself must never leak
    for _ in range(20):
        w.end_day()
    assert z.has[E] == 500
    w.audit()


def test_leak_ground_energy_and_443_14_static_machine():
    w = CrewsGround(5102, people=6, leak_rate=0.05, being_buffer=1000, machine_buffer=500, ground_buffer=0)
    w.engineer = lambda text, shares: ({"go": 0.6}, "")
    p = next(iter(w.people.values()))
    w.bring(p, E, 2000)
    # Drop 20.00E onto ground
    res = w.act(p.name, {"do": "give", "to": "ground", "what": E, "units": 20, "text": ""})
    assert "Not done" not in res
    assert w.ground[tuple(p.at)].has[E] == 2000

    # Machine holding 443.14E (44314 hundredths) -> excess 43814 * 0.05 = 2190.7 -> leaks 2190 on night 1
    z = w.stand(p, "tank")
    z.body["iron"] = 2400
    w.made["iron"] += 2400
    w.bring(z, E, 44314)

    w.end_day()
    assert w.ground[tuple(p.at)].has[E] == 1900  # 5% of 20.00E = 1.00E leaked
    assert z.has[E] == 44314 - 2190
    leaks = [e for e in w.log if e["kind"] == "leak"]
    assert len(leaks) == 1
    assert leaks[0]["ground"] == 100
    assert leaks[0]["machines"] >= 2190  # z leaked 2190 plus any initial starter machines above 5.00E
    w.audit()


def test_relay_p3_direct_arrival_order_snipe_and_machine_custody():
    def run_order(first_idx: int):
        w = _make_world(5103, n_relays=2, leak_rate=0.0)
        r = w.relays[1]
        r.need = {"iron": 400, "salt": 400}
        r.reward = 2400
        names = list(w.people)[:2]
        a, b = w.people[names[first_idx]], w.people[names[1 - first_idx]]
        a.at = b.at = r.at
        w.bring(a, "iron", 400)
        w.bring(a, "salt", 399)
        w.bring(b, "salt", 1)
        a_before, b_before = a.has[E], b.has[E]

        w.act(a.name, {"do": "give", "to": r.name, "what": "iron", "units": 4, "text": ""})
        w.act(a.name, {"do": "give", "to": r.name, "what": "salt", "units": 3.99, "text": ""})
        assert a.has[E] == a_before and b.has[E] == b_before
        said = w.act(b.name, {"do": "give", "to": r.name, "what": "salt", "units": 0.01, "text": ""})
        assert "24.00 energy" in said
        assert a.has[E] == a_before
        assert b.has[E] == b_before + 2400

        deposits = [e for e in w.log if e["kind"] == "relay_deposit"]
        relays = [e for e in w.log if e["kind"] == "relay"]
        assert len(deposits) == 3
        assert {d["by"] for d in deposits} == {a.name, b.name}
        assert len(relays) == 1 and relays[0]["by"] == b.name and relays[0]["reward"] == 2400
        w.audit()
        return relays[0]["by"], relays[0]["reward"]

    finisher_1, pay_1 = run_order(0)
    finisher_2, pay_2 = run_order(1)
    assert pay_1 == pay_2 == 2400
    assert finisher_1 != finisher_2

    # Machine custody under orders: walking cart completes relay -> payout lands in MACHINE store
    w = _make_world(5103, n_relays=2, leak_rate=0.0)
    r = w.relays[1]
    r.need = {"iron": 400, "salt": 400}
    r.reward = 2400
    boss = next(iter(w.people.values()))
    boss.at = r.at
    w.bring(boss, "iron", 400)
    w.act(boss.name, {"do": "give", "to": r.name, "what": "iron", "units": 4, "text": ""})

    cart = w.stand(boss, "go")
    cart.body["iron"] = 2400
    w.made["iron"] += 2400
    w.judged(cart)
    w.bring(cart, E, 200)
    w.bring(cart, "salt", 400)
    boss_before = boss.has[E]
    res = w.act(boss.name, {"do": "orders", "to": cart.name, "text": f"go to {r.name}; give all salt to {r.name}; stop"})
    assert "Not done" not in res
    w.pass_time(2)
    assert boss.has[E] == boss_before
    assert cart.has[E] == 200 + 2400
    relays = [e for e in w.log if e["kind"] == "relay"]
    assert len(relays) == 1 and relays[0]["by"] == cart.name
    w.audit()


def test_relay_oversupply_carryover_rotation_zero_payout_and_guards():
    w = _make_world(5104, n_relays=2, relay_rotate_days=10, leak_rate=0.0)
    r = w.relays[1]
    r.need = {"iron": 400, "salt": 400}
    r.reward = 2400
    p = next(iter(w.people.values()))
    p.at = r.at

    # Reject energy, take, and force on a relay
    assert "Not done" in w.act(p.name, {"do": "give", "to": r.name, "what": E, "units": 1, "text": ""})
    assert "Not done" in w.act(p.name, {"do": "force", "to": r.name, "what": "break", "units": 1, "text": ""})
    cart = w.stand(p, "go")
    cart.body["iron"] = 2400
    w.made["iron"] += 2400
    w.judged(cart)
    assert "Not done" not in w.act(p.name, {"do": "orders", "to": cart.name, "text": f"take 1 iron from {r.name}; stop"})
    w.pass_time(2)
    assert "nothing can be taken out" in cart.trouble

    # Oversupply: 8 iron + 9 salt -> 2 completions (48E), 1.00 salt carryover
    w.bring(p, "iron", 800)
    w.bring(p, "salt", 900)
    before = p.has[E]
    w.act(p.name, {"do": "give", "to": r.name, "what": "iron", "units": 8, "text": ""})
    w.act(p.name, {"do": "give", "to": r.name, "what": "salt", "units": 9, "text": ""})
    assert p.has[E] == before + 4800
    assert r.has["salt"] == 100 and r.has["iron"] == 0
    assert len([e for e in w.log if e["kind"] == "relay"]) == 2

    # Advance across rotation day (day 1 -> day 11): carryover survives, no unattributed payout
    w.bring(p, E, 5000)
    old_need = dict(r.need)
    for _ in range(10):
        w.end_day()
    assert w.day == 11
    assert r.has["salt"] == 100
    assert len([e for e in w.log if e["kind"] == "relay"]) == 2
    assert r.rotates_day == 21
    assert r.need != old_need or len(r.schedule) == 1
    day_snaps = [e for e in w.log if e["kind"] == "day"]
    assert day_snaps[-1]["relays"][0]["store"] == {"salt": 100}
    w.audit()

    # Zero-payout control arm
    w0 = _make_world(5104, n_relays=2, relay_payout_scale=0.0, leak_rate=0.0)
    r0 = w0.relays[1]
    r0.need = {"iron": 400, "salt": 400}
    p0 = next(iter(w0.people.values()))
    p0.at = r0.at
    w0.bring(p0, "iron", 400)
    w0.bring(p0, "salt", 400)
    before0 = p0.has[E]
    w0.act(p0.name, {"do": "give", "to": r0.name, "what": "iron", "units": 4, "text": ""})
    w0.act(p0.name, {"do": "give", "to": r0.name, "what": "salt", "units": 4, "text": ""})
    assert p0.has[E] == before0
    assert r0.has["iron"] == 0 and r0.has["salt"] == 0
    assert len([e for e in w0.log if e["kind"] == "relay" and e["reward"] == 0]) == 1
    w0.audit()


def test_v2_rng_isolation_neutral_rules_and_idle_notice():
    w1 = Crews(5105, people=50, v2=True)
    w2 = Crews(5105, people=50, v2=True, relay_payout_scale=0.5)
    w_v1 = Crews(5105, people=50)

    # Relays do not perturb terrain/stores/starting seats relative to v1
    assert w1.sites == w_v1.sites
    assert list(w1.people) == list(w_v1.people)
    assert [r.at for r in w1.relays.values()] == [r.at for r in w2.relays.values()]
    assert [r.need for r in w1.relays.values()] == [r.need for r in w2.relays.values()]
    assert len(w1.relays) == 4

    # Neutral rules: factual leak + relay paragraphs, ZERO economic jargon
    rules = w1.rules()
    assert "leaks away into the air" in rules
    assert "RELAYS" in rules
    assert "nothing from 6 deep on" in rules
    for banned in ("market", "price", "profit", "wage", "firm", "contract", "credit", "strategy"):
        assert not re.search(rf"\b{banned}s?\b", rules, flags=re.IGNORECASE), banned

    # View includes Relays line, and report shows factual idle notice for cart without orders
    p = next(iter(w1.people.values()))
    w1.engineer = lambda text, shares: ({"go": 0.7}, "")
    cart = w1.stand(p, "cart")
    cart.body["iron"] = 2400
    w1.made["iron"] += 2400
    w1.judged(cart)
    view_text = w1.view(p.name)
    assert "Relays:" in view_text
    assert "no orders (standing idle)" in view_text
    assert "Relays:" in w1.glance(p.name)
