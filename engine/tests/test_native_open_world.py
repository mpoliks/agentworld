"""Comprehensive unit & invariant tests for Open World v3 (scripts/swarm/native/open_world.py)."""

from __future__ import annotations

import re
import time

from scripts.swarm.native import sandbox_run
from scripts.swarm.native.open_world import (
    ANOMALY_ORDER,
    BIOME_NAMES,
    HEAR_LOCAL,
    OPEN_MATTER,
    OpenWorld,
    OpenWorldGround,
)
from scripts.swarm.native.sandbox import E, dist


def test_scale_biomes_and_matched_seed_determinism():
    w1 = OpenWorld(2001, people=150)
    w2 = OpenWorld(2001, people=150)

    assert len(w1.people) == 150
    assert w1.size == 240  # 57,600 tiles (~73x old 28x28 — ~15-25 days to cross on foot!)
    assert len(w1.matter) == len(OPEN_MATTER) == 22
    assert len(w1.anomalies) == 18
    assert {a.archetype for a in w1.anomalies.values()} == set(ANOMALY_ORDER)
    assert len(w1.relays) == 6

    # All 6 biomes appear on the continent
    sampled_biomes = {w1.biomes.at((x, y)) for x in range(0, w1.size, 10) for y in range(0, w1.size, 10)}
    assert sampled_biomes == set(BIOME_NAMES)

    # Bit-for-bit matched-seed determinism across arms
    assert w1.sites == w2.sites
    assert [a.at for a in w1.anomalies.values()] == [a.at for a in w2.anomalies.values()]
    assert [r.at for r in w1.relays.values()] == [r.at for r in w2.relays.values()]
    assert list(w1.people) == list(w2.people)
    for name in w1.people:
        p1, p2 = w1.people[name], w2.people[name]
        assert p1.at == p2.at
        assert p1.has == p2.has
        assert p1.memory == p2.memory
        assert w1.temperaments[name] == w2.temperaments[name]
    w1.audit()


def test_diverse_starting_states_and_freed_voice():
    w = OpenWorld(2002, people=150)
    energies = [p.has[E] for p in w.people.values()]
    assert min(energies) < 1800 and max(energies) > 3200
    assert len(set(w.temperaments.values())) == 12
    assert len({w.biomes.at(p.at) for p in w.people.values()}) >= 4
    assert any("rumour" in p.memory for p in w.people.values())

    # Freed voice: no forced status-report straitjacket, no economic jargon in rules()
    how_text = w.how(sandbox_run.HOW)
    assert "with names and numbers, so that a reader who knows nothing else" not in how_text
    assert "thoughts, rumours, doubts" in how_text
    rules_text = w.rules()
    assert "THE WIDE LAND, BIOMES & STRANGE PLACES" in rules_text
    assert "LOCAL VOICE, SIGNALS & PHYSICAL WRITINGS" in rules_text
    assert "reaches them wherever they are" not in rules_text
    for banned in ("market", "price", "profit", "wage", "firm", "contract", "credit", "strategy"):
        assert not re.search(rf"\b{banned}s?\b", rules_text, flags=re.IGNORECASE), banned


def test_local_speech_and_signal_tower_relay_chain():
    w = OpenWorld(2003, people=50)
    w.engineer = lambda text, shares: ({"signal": 0.8}, "copper-glass signal tower")
    names = list(w.people)[:2]
    a, b = w.people[names[0]], w.people[names[1]]
    a.at = (10, 10)
    b.at = (38, 10)  # 28 tiles away (> HEAR_LOCAL=5)
    assert dist(a.at, b.at) > HEAR_LOCAL

    # Direct say fails across 28 tiles (breaks global Slack!)
    blocked = w.act(a.name, {"do": "say", "to": b.name, "what": "", "units": 0, "text": "Can you hear me?"})
    assert "Not done" in blocked and "signal tower" in blocked

    # Build a powered signal tower with a lens next to speaker (range 19 + 12 = 31 >= 28)
    tower = w.stand(a, "signal tower")
    tower.body["copper"] = 1400
    tower.body["glass"] = 1000
    w.made["copper"] += 1400
    w.made["glass"] += 1000
    w.judged(tower)
    w.bring(tower, E, 200)
    w.bring(tower, "lens", 100)

    sent = w.act(a.name, {"do": "say", "to": b.name, "what": "", "units": 0, "text": "Meet at the basalt arch."})
    assert "Relayed to" in sent and tower.name in sent
    assert any("[signal via" in m and "basalt arch" in m for m in b.mail)
    assert any(e["kind"] == "signal" and e["by"] == a.name for e in w.log)
    assert tower.has[E] == 190
    w.audit()


def test_local_public_books_physical_scrolls_post_and_multisig_charter():
    w = OpenWorld(2004, people=50)
    names = list(w.people)[:2]
    a, b = w.people[names[0]], w.people[names[1]]
    a.at = (5, 5)
    b.at = (30, 30)
    w.book(a.name)["public"].append((1, "My secret oath in the north."))

    # Distant public-book spying is blocked
    far_read = w.act(b.name, {"do": "read", "to": a.name, "what": "", "units": 0, "text": ""})
    assert "Not done" in far_read

    # Bring b next to a: local public-book read succeeds
    b.at = (6, 5)
    near_read = w.act(b.name, {"do": "read", "to": a.name, "what": "", "units": 0, "text": ""})
    assert "secret oath" in near_read

    # Create physical scroll, hand to b, b posts as stele, a co-signs -> multi-signature charter!
    w.bring(a, "clay", 200)
    made = w.act(a.name, {"do": "write", "to": "new", "what": "clay", "units": 0, "text": "Charter of the Ridge"})
    assert "Created writing 1" in made
    handed = w.act(a.name, {"do": "give", "to": b.name, "what": "writing 1", "units": 0, "text": ""})
    assert b.name in handed
    posted = w.act(b.name, {"do": "post", "to": "writing 1", "what": "", "units": 0, "text": ""})
    assert "stands posted" in posted
    signed = w.act(b.name, {"do": "sign", "to": "writing 1", "what": "", "units": 0, "text": "I witness this border"})
    assert "2 distinct hands" in signed
    assert any(e["kind"] == "sign" and set(e["signers"]) == {a.name, b.name} for e in w.log)
    w.audit()


def test_opaque_anomalies_inspect_activate_and_conservation():
    w = OpenWorld(2005, people=50)
    p = next(iter(w.people.values()))

    # Un-surveyed view hides exact counts for distant sites within SEE (without a lens)
    p = next(q for q in w.people.values() if q.has["lens"] == 0)
    near_site = next(at for at in w.sites if at[0] >= 2 and at != p.at)
    p.at = (near_site[0] - 2, near_site[1])
    foggy = w.about_site(near_site, viewer=p.name)
    assert any(word in foggy for word in ("abundant", "modest", "scarce"))
    insp = w.act(p.name, {"do": "inspect", "to": "", "what": "", "units": 0, "text": ""})
    assert "Biome:" in insp
    clear = w.about_site(near_site, viewer=p.name)
    assert "(" in clear  # exact numeric reading unlocked after survey

    # Vitrified ring: inspect -> feed quartz + copper -> halves leak & adds +1 look!
    ring = next(a for a in w.anomalies.values() if a.archetype == "vitrified_ring")
    p.at = ring.at
    seen = w.act(p.name, {"do": "inspect", "to": ring.name, "what": "", "units": 0, "text": ""})
    assert "fused copper and clear crystal" in seen
    w.bring(p, "quartz", 300)
    w.bring(p, "copper", 300)
    looks_before = w.looks(p)
    w.act(p.name, {"do": "give", "to": ring.name, "what": "quartz", "units": 3, "text": ""})
    resp = w.act(p.name, {"do": "give", "to": ring.name, "what": "copper", "units": 3, "text": ""})
    assert "It responds!" in resp
    assert ring.active(w.day)
    assert w.looks(p) == looks_before + 1

    # Pitch dome: feed coal + sulfur -> 20E + 2 resin surge
    dome = next(a for a in w.anomalies.values() if a.archetype == "pitch_dome")
    p.at = dome.at
    w.bring(p, "coal", 200)
    w.bring(p, "sulfur", 200)
    e_before = p.has[E]
    w.act(p.name, {"do": "give", "to": dome.name, "what": "coal", "units": 2, "text": ""})
    resp2 = w.act(p.name, {"do": "give", "to": dome.name, "what": "sulfur", "units": 2, "text": ""})
    assert "20.00 energy" in resp2
    assert p.has[E] == e_before + 2000 and p.has["resin"] >= 200
    w.audit()


def test_open_compound_synthesis_local_recipes_tonic_and_sealant():
    w = OpenWorld(2006, people=50)
    names = list(w.people)[:2]
    a, b = w.people[names[0]], w.people[names[1]]
    w.bring(a, "iron", 200)
    w.bring(a, "coal", 200)
    w.bring(a, "herbs", 200)
    w.bring(a, "salt", 200)
    w.bring(a, "resin", 200)
    w.bring(a, "sulfur", 200)
    w.bring(a, "stone", 200)

    # Combine iron + coal -> steel (local knowledge only!)
    res = w.act(a.name, {"do": "combine", "to": "", "what": "iron and coal", "units": 2, "text": ""})
    assert "steel" in res
    assert a.has["steel"] > 0
    assert "steel" in w.known_recipes[a.name]
    assert "steel" not in w.known_recipes.get(b.name, set())

    # Combine herbs + salt -> tonic, and use tonic
    w.act(a.name, {"do": "combine", "to": "", "what": "herbs and salt", "units": 2, "text": ""})
    assert a.has["tonic"] >= 100
    cost_before = w.cost(a, "live", w.live)
    used = w.act(a.name, {"do": "use", "to": "", "what": "tonic", "units": 0, "text": ""})
    assert "waking takes less energy" in used
    assert w.cost(a, "live", w.live) < cost_before

    # Failed synthesis consumes small sample and preserves audit
    fail = w.act(a.name, {"do": "combine", "to": "", "what": "stone and resin", "units": 1, "text": ""})
    assert "nothing new formed" in fail
    w.audit()


def test_150_agent_continental_multi_day_conservation_and_speed():
    t0 = time.time()
    w = OpenWorldGround(2007, people=150)
    for _ in range(5):
        w.end_day()
    elapsed = time.time() - t0
    assert elapsed < 10.0, f"150-agent 5-day tick took {elapsed:.2f}s"
    assert len(w.awake()) >= 120
    day_snaps = [e for e in w.log if e["kind"] == "day"]
    assert day_snaps[-1]["anomalies"] and len(day_snaps[-1]["anomalies"]) == 18
    assert day_snaps[-1]["relays"] and len(day_snaps[-1]["relays"]) == 6
    w.audit()


def test_open_ended_custom_synthesis_and_use_traits():
    w = OpenWorld(2008, people=50)
    a = next(iter(w.people.values()))
    w.bring(a, "sulfur", 200)
    w.bring(a, "coal", 200)
    w.bring(a, "quartz", 200)
    w.bring(a, "timber", 200)

    # Custom volatile flare (sulfur + coal + description) -> registered in w.matter & usable for burst energy!
    res = w.act(a.name, {"do": "combine", "to": "", "what": "sulfur and coal", "units": 2, "text": "black powder flare"})
    assert "black powder" in res and "volatility" in res
    assert "black powder" in w.matter and a.has["black powder"] >= 100
    e_before = a.has[E]
    used = w.act(a.name, {"do": "use", "to": "", "what": "black powder", "units": 0, "text": ""})
    assert "3.50 energy" in used and a.has[E] == e_before + 350

    # Custom optical scope (quartz + timber + description) -> usable to survey SEE + 4!
    res2 = w.act(a.name, {"do": "combine", "to": "", "what": "quartz and timber", "units": 2, "text": "survey prism scope"})
    assert "survey prism" in res2 and "optics" in res2
    scan = w.act(a.name, {"do": "use", "to": "", "what": "survey prism", "units": 0, "text": ""})
    assert "Scanning through survey prism" in scan
    w.audit()


def test_continental_events_dust_storm_and_matched_determinism():
    w1 = OpenWorld(2009, people=50)
    w2 = OpenWorld(2009, people=50)
    for _ in range(10):
        w1.end_day()
        w2.end_day()
    evs1 = [e for e in w1.log if e["kind"] == "world_event"]
    evs2 = [e for e in w2.log if e["kind"] == "world_event"]
    assert evs1 == evs2  # bit-for-bit matched across arms!
    assert any(e["event"] == "anomaly_surge" for e in evs1)

    # Verify dust storm physically shortens local voice to 2 tiles
    names = list(w1.people)[:2]
    a, b = w1.people[names[0]], w1.people[names[1]]
    a.awake = b.awake = True
    a.at = (20, 20)
    b.at = (24, 20)  # 4 tiles away: normally within HEAR_LOCAL=5
    w1.world_events.append({"event": "dust_storm", "at": [20, 20], "radius": 10, "until": w1.day + 2})
    blocked = w1.act(a.name, {"do": "say", "to": b.name, "what": "", "units": 0, "text": "Can you hear through the dust?"})
    assert "Not done" in blocked
    w1.audit()


def test_regional_climate_drift_push_pull_and_determinism():
    w1 = OpenWorld(2010, people=50)
    w2 = OpenWorld(2010, people=50)
    assert w1.regional_drifts == w2.regional_drifts
    assert len(w1.regional_drifts) == 2
    dry = next(d for d in w1.regional_drifts if d["event"] == "regional_desiccation")
    bloom = next(d for d in w1.regional_drifts if d["event"] == "regional_bloom")
    dry_at, bloom_at = tuple(dry["at"]), tuple(bloom["at"])

    # Advance to Day 20 (mid-ramp of desiccation + bloom)
    for _ in range(19):
        w1.end_day()
        w2.end_day()
    assert w1.day == 20
    assert w1._drift_severity(dry) > 0.4
    assert w1._drift_severity(bloom) > 0.4

    # Desiccation lowers spring flow; bloom boosts spring flow
    assert w1.springs(dry_at, 1000) < 750
    assert w1.springs(bloom_at, 1000) > 1200

    # Sensory cue surfaces in view() when standing in the drying basin
    p = next(iter(w1.awake()))
    p.at = dry_at
    assert "local springs are drying out" in w1.view(p.name)
    p.at = bloom_at
    assert "warm tremors and rich seepage" in w1.view(p.name)

    # Identical world_events across matched seeds
    e1 = [e for e in w1.log if e["kind"] == "world_event" and e.get("event") in ("regional_desiccation", "regional_bloom")]
    e2 = [e for e in w2.log if e["kind"] == "world_event" and e.get("event") in ("regional_desiccation", "regional_bloom")]
    assert len(e1) == 2 and e1 == e2
    w1.audit()


def test_generational_newcomer_turnover_blank_slate_and_conservation():
    w = OpenWorld(2011, people=50)
    # Give a veteran a discovered recipe so we can verify newcomers don't inherit private recipes
    vet = next(iter(w.people.values()))
    w.known_recipes.setdefault(vet.name, set()).add("steel")

    # Advance to Day 10 -> periodic frontier wanderer arrives
    for _ in range(9):
        w.end_day()
    assert w.day == 10
    assert any(a["reason"] == "frontier_wanderer" for a in w.arrivals)
    newcomer_name = w.arrivals[0]["name"]
    nc = w.people[newcomer_name]
    assert nc.parent is None
    assert "knowing nobody here" in nc.memory
    assert "steel" not in w.known_recipes.get(newcomer_name, set())
    # Morning day snapshot includes the arriving newcomer
    last_day = next(e for e in reversed(w.log) if e["kind"] == "day")
    assert newcomer_name in last_day["people"]

    # Force a death and verify replacement arrival spawns next morning with exact audit
    victim = next(p for p in w.living() if p.name != newcomer_name)
    victim.gone = "died"
    w.fall(victim)
    # Also mark one more dead so living < initial_people (since 1 wanderer was already added)
    victim2 = next(p for p in w.living() if p.name != newcomer_name)
    victim2.gone = "died"
    w.fall(victim2)
    before_repl = sum(a["reason"] == "replacement" for a in w.arrivals)
    w.end_day()
    assert sum(a["reason"] == "replacement" for a in w.arrivals) > before_repl
    w.audit()


