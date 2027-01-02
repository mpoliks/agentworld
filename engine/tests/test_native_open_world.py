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
    assert "in your own words" in how_text and "what you noticed, remember, suspect, doubt or intend" in how_text
    rules_text = w.rules()
    assert "THE WIDE LAND" in rules_text
    assert "LOCAL VOICE, SIGNALS & PHYSICAL WRITINGS" in rules_text
    assert "reaches them wherever they are" not in rules_text
    # No prescriptive physics spoilers in rules() — let agents discover terrain, hearth, anomaly, and recipe physics!
    for spoiler in ("heat furnaces further", "regrow faster", "sharing a shelter", "anomaly 1", "place matter into them"):
        assert spoiler not in rules_text, spoiler
    # the form of acts says the same as the rules, and neither speaks of what holds for the whole land
    assert "wherever they are" not in how_text and f"for those within {HEAR_LOCAL} tiles" in how_text
    assert "search all writings" not in how_text and "all public books" not in how_text and "all that can be read from where you are" in how_text
    assert "the public books of others" not in rules_text and "the public books of those within" in rules_text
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

    # Non-reacting pair fails identically regardless of wording ("nonsense dust", "hard black paste", or "")!
    from scripts.swarm.native.open_world import COMPOUND_RECIPES

    bad_pair = next(
        (m1, m2)
        for m1 in ("stone", "clay", "fibre", "timber", "sand", "ore")
        for m2 in ("resin", "timber", "stone", "sand", "fibre")
        if m1 < m2 and (m1, m2) not in w.world_recipes and (m1, m2) not in COMPOUND_RECIPES
    )
    w.bring(a, bad_pair[0], 400)
    w.bring(a, bad_pair[1], 400)
    for wording in ("", "nonsense dust", "a hard black paste", "any compound"):
        fail = w.act(a.name, {"do": "combine", "to": "", "what": f"{bad_pair[0]} and {bad_pair[1]}", "units": 1, "text": wording})
        assert "nothing new held together" in fail, (bad_pair, wording, fail)
    assert "nonsense dust" not in w.matter and "any compound" not in w.matter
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
    w_match = OpenWorld(2008, people=50)
    assert w.world_recipes == w_match.world_recipes  # bit-for-bit matched across arms!

    names = list(w.people)[:2]
    a, b = w.people[names[0]], w.people[names[1]]
    w.bring(a, "sulfur", 400)
    w.bring(a, "coal", 400)
    w.bring(b, "sulfur", 400)
    w.bring(b, "coal", 400)

    # First discoverer names the volatile sulfur+coal reaction -> "black powder"
    res = w.act(a.name, {"do": "combine", "to": "", "what": "sulfur and coal", "units": 2, "text": "black powder flare"})
    assert "black powder" in res and "volatility" in res
    assert "black powder" in w.matter and a.has["black powder"] >= 100
    # Second being repeating the same pair with empty or different wording gets the EXACT SAME substance!
    res_b = w.act(b.name, {"do": "combine", "to": "", "what": "coal and sulfur", "units": 2, "text": ""})
    assert "black powder" in res_b and b.has["black powder"] >= 100
    e_before = a.has[E]
    works_before = a.works
    used = w.act(a.name, {"do": "use", "to": "", "what": "black powder", "units": 0, "text": ""})
    assert "1.60 energy" in used and a.has[E] == e_before + 160 and a.works == works_before - 1
    # Second volatile use on the same day is blocked (no infinite energy spam!)
    w.bring(a, "black powder", 200)
    blocked_use = w.act(a.name, {"do": "use", "to": "", "what": "black powder", "units": 0, "text": ""})
    assert "Not done" in blocked_use and "already ignited" in blocked_use

    # Pure optics reaction in this world's deterministic table works with noisy wording (never named "any compound"!)
    opt_pair = next(
        pair
        for pair, spec in w.world_recipes.items()
        if "optics" in spec["traits"] and "volatility" not in spec["traits"] and "medicinal" not in spec["traits"]
    )
    w.bring(a, opt_pair[0], 400)
    w.bring(a, opt_pair[1], 400)
    res2 = w.act(a.name, {"do": "combine", "to": "", "what": f"{opt_pair[0]} and {opt_pair[1]}", "units": 2, "text": "any remaining compound"})
    opt_name = w.world_recipes[opt_pair]["name"]
    assert opt_name and "any" not in opt_name and "remaining" not in opt_name
    assert opt_name in res2 and "optics" in res2
    scan = w.act(a.name, {"do": "use", "to": "", "what": opt_name, "units": 0, "text": ""})
    assert f"Scanning through {opt_name}" in scan

    # Recursive higher-order blending: discoveries can be blended further, and chemistry depends on composition, NOT name!
    w_alt = OpenWorld(2008, people=50)
    a2 = next(iter(w_alt.people.values()))
    w_alt.bring(a2, "sulfur", 400)
    w_alt.bring(a2, "coal", 400)
    # Give the EXACT same coal+sulfur discovery a completely different name in w_alt ("brimstone charge" vs "black powder")
    w_alt.act(a2.name, {"do": "combine", "to": "", "what": "coal and sulfur", "units": 2, "text": "brimstone charge"})
    assert "brimstone charge" in w_alt.matter
    # Test combining the discovery with every raw material in both worlds: identical set of reactions must succeed!
    hits_1, hits_2 = [], []
    for raw in ("ore", "copper", "quartz", "clay", "salt", "timber", "obsidian", "resin", "herbs", "iron", "glass"):
        w.bring(a, "black powder", 200)
        w.bring(a, raw, 200)
        w_alt.bring(a2, "brimstone charge", 200)
        w_alt.bring(a2, raw, 200)
        r1 = w.act(a.name, {"do": "combine", "to": "", "what": f"black powder and {raw}", "units": 1, "text": ""})
        r2 = w_alt.act(a2.name, {"do": "combine", "to": "", "what": f"brimstone charge and {raw}", "units": 1, "text": ""})
        if "nothing new held together" not in r1:
            hits_1.append(raw)
        if "nothing new held together" not in r2:
            hits_2.append(raw)
    assert hits_1 == hits_2 and len(hits_1) >= 1  # recursive higher-order reactions work & are name-independent!

    # Longest-match parser: "clay-fibre mortar and coal" parses ["clay-fibre mortar", "coal"], NOT ["clay", "clay-fibre mortar"]!
    w.matter = (*w.matter, "clay-fibre mortar")
    assert w._parse_combine_materials("clay-fibre mortar and coal") == ["clay-fibre mortar", "coal"]
    assert w._parse_combine_materials("coal with clay-fibre mortar") == ["coal", "clay-fibre mortar"]
    w.audit()
    w_alt.audit()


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

    # Default mode (replace_dead=False): deaths do NOT inject confounding replacement energy across matched arms
    victim = next(p for p in w.living() if p.name != newcomer_name)
    victim.gone = "died"
    w.fall(victim)
    victim2 = next(p for p in w.living() if p.name != newcomer_name)
    victim2.gone = "died"
    w.fall(victim2)
    before_repl = sum(a["reason"] == "replacement" for a in w.arrivals)
    w.end_day()
    assert sum(a["reason"] == "replacement" for a in w.arrivals) == before_repl
    # Explicit opt-in replace_dead=True spawns replacements cleanly with exact audit
    w.replace_dead = True
    w.end_day()
    assert sum(a["reason"] == "replacement" for a in w.arrivals) > before_repl
    w.audit()


def test_adversarial_hardening_cooldowns_no_gps_leaks_room_cap_and_horizon():
    w = OpenWorld(2016, people=50)
    a = w.awake()[0]

    # 1. Pitch dome cannot be spammed while active (no same-day +100E ATM!)
    dome = next(an for an in w.anomalies.values() if an.archetype == "pitch_dome")
    a.at = dome.at
    w.bring(a, "coal", 600)
    w.bring(a, "sulfur", 600)
    w.act(a.name, {"do": "give", "to": dome.name, "what": "coal", "units": 2, "text": ""})
    resp = w.act(a.name, {"do": "give", "to": dome.name, "what": "sulfur", "units": 2, "text": ""})
    assert "It responds!" in resp and dome.active(w.day)
    spam = w.act(a.name, {"do": "give", "to": dome.name, "what": "coal", "units": 2, "text": ""})
    assert "Not done" in spam and "already active" in spam

    # 2. Zero GPS trilateration distance leaks on distant beings or undiscovered anomalies
    far_p = max(w.awake(), key=lambda q: dist(q.at, a.at))
    far_a = max(w.anomalies.values(), key=lambda an: dist(an.at, a.at))
    for msg in (
        w.act(a.name, {"do": "say", "to": far_p.name, "what": "", "units": 0, "text": "ping"}),
        w.act(a.name, {"do": "read", "to": far_p.name, "what": "", "units": 0, "text": ""}),
        w.act(a.name, {"do": "inspect", "to": far_a.name, "what": "", "units": 0, "text": ""}),
        w.act(a.name, {"do": "give", "to": far_a.name, "what": "coal", "units": 1, "text": ""}),
    ):
        assert "Not done" in msg and "tiles away" not in msg, msg

    # 3. do_sign enforces ROOM=2000 (no context-bomb stele bloat!)
    w.bring(a, "clay", 100)
    w.act(a.name, {"do": "write", "to": "stele", "what": "clay", "units": 0, "text": "Boundary charter"})
    blocked_sign = None
    for _ in range(15):
        out = w.act(a.name, {"do": "sign", "to": "writing 1", "what": "", "units": 0, "text": "X" * 220})
        if "Not done" in out:
            blocked_sign = out
            break
    assert blocked_sign and "room for only" in blocked_sign
    assert w.writings[1].size() <= 2000

    # 4. Distant undiscovered relay within 9..22 tiles gives subtle horizon silhouette without leaking coordinates or 'relay '
    r1 = next(iter(w.relays.values()))
    w.known_relays.pop(a.name, None)
    a.at = (max(1, r1.at[0] - 14), r1.at[1]) if r1.at[0] > 16 else (min(w.size - 2, r1.at[0] + 14), r1.at[1])
    page = w.view(a.name)
    assert "tall metallic mast glints" in page
    assert "relay " not in page.lower() and f"{r1.at[0]},{r1.at[1]}" not in page
    w.audit()


def test_a_search_goes_only_through_what_can_be_read_from_here():
    w = OpenWorld(2010, people=50)
    a = w.awake()[0]
    far = max(w.awake(), key=lambda q: dist(q.at, a.at))
    near = next(q for q in w.awake() if q not in (a, far))
    near.at = (a.at[0], a.at[1])
    look = {"do": "read", "to": "all", "what": "", "units": 0, "text": "quartz copper"}
    for q in (far, near):
        w.bring(q, "clay", 300)
        w.book(q.name)["public"].append((1, f"{q.name} put quartz and copper together."))
    assert dist(far.at, a.at) > 40
    got = w.act(a.name, look)
    assert near.name in got and far.name not in got
    # it goes on working once somebody has written a scroll, which it did not
    assert "Posted writing 1" in w.act(near.name, {"do": "write", "to": "stele", "what": "clay", "units": 0, "text": "Copper and quartz wake the ring."})
    assert "Posted writing 2" in w.act(far.name, {"do": "write", "to": "stele", "what": "clay", "units": 0, "text": "Quartz and copper do nothing."})
    got = w.act(a.name, look)
    assert "writing 1" in got and "wake the ring" in got and "writing 2" not in got and far.name not in got
    # and a stele stands on the page once
    assert w.view(a.name).count("writing 1 at") == 1


def test_the_ring_hums_only_while_it_works():
    w = OpenWorld(2011, people=50)
    a, ring = w.awake()[0], next(x for x in w.anomalies.values() if x.archetype == "vitrified_ring")
    a.at = ring.at
    assert "humming" not in w.view(a.name) and "vitrified pillars" in w.view(a.name)
    ring.active_until = w.day + 2
    assert "humming softly" in w.view(a.name)


def test_the_cast_of_the_open_world_is_the_one_approved_and_the_same_for_every_price():
    from scripts.swarm.native import handover, model_screen

    cast = handover.OPEN_PANEL
    assert sum(v[1] for v in cast.values()) == handover.PEOPLE
    assert {m: v[1] for m, v in cast.items() if m not in handover.PANEL} == {"aion2": 6, "mistral5flash": 6, "grok43": 4}
    assert all(m in model_screen.HOSTS | model_screen.NONE | model_screen.MORE for m in cast)
    deal = handover.seats(7, False, 150, cast)
    assert len(deal) == 150 and deal.count("aion2") == 18 and deal == handover.seats(7, False, 150, cast)
    assert sorted(handover.seats(7, False)) == sorted(m for m, v in handover.PANEL.items() for _ in range(v[1]))  # the older worlds keep theirs


def test_the_runner_plays_an_open_world_with_stand_ins_and_goes_on_with_it(tmp_path, monkeypatch):
    import json
    import pickle
    import sys

    from scripts.swarm.native import anything_run, handover
    from scripts.swarm.native import hive_run as hr

    asked = set()

    class Scripted:
        def __init__(self, m, *a, **k):
            self.m, self.most = m, 0

        def __call__(self, payload):
            asked.add(self.m)
            acts = [{"do": "gather", "to": "", "what": "", "units": 2, "text": ""}, {"do": "say", "to": "all", "what": "", "units": 0, "text": "Hello."}, {"do": "read", "to": "all", "what": "", "units": 0, "text": ""}]
            return {"content": json.dumps({"think": "", "private": "a", "public": "b", "acts": acts, "then": "done"}), "tokens": 200, "cost": 0}

    monkeypatch.setattr(hr, "OUT", tmp_path)
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Scripted)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(sandbox_run, "spares", lambda m: ())
    monkeypatch.setattr(anything_run.subprocess, "check_output", lambda *a, **k: "")
    for days in ("1", "2"):
        monkeypatch.setattr(sys, "argv", ["x", "--open-world", "--seed", "9", "--days", days, "--cap", "1", "--think-scale", "0.25", "--spend-approved"])
        anything_run.main()
    folder = tmp_path / "sandbox-open-9-think25"
    w = pickle.loads((folder / "days" / "3.pkl").read_bytes())
    game = json.loads((folder / "game.json").read_text())
    assert type(w) is OpenWorld and w.think_scale == 0.25 and w.engineer is None
    assert set(handover.OPEN_PANEL) <= asked and [game["minds"][n] for n in list(w.people)[:50]] == handover.seats(9, False, 50, handover.OPEN_PANEL)
    assert sum(e["kind"] == "looked up" for e in w.log) >= 100 and not any("unclear" in json.dumps(e) for e in w.log)


def test_view_register_fogged_relays_ruin_steles_and_equal_length_metrics():
    from scripts.swarm.native.open_world_metrics import _discourse_stats

    w = OpenWorld(2012, people=50)
    a = w.awake()[0]
    far_from_relays = next(
        (x, y)
        for x in range(10, w.size - 10, 5)
        for y in range(10, w.size - 10, 5)
        if all(dist((x, y), r.at) > 20 for r in w.relays.values())
    )
    a.at = far_from_relays
    a.guard = 0
    w.known_relays.pop(a.name, None)
    v = w.view(a.name)
    assert "\nRELAYS\n" not in v
    assert "Guard on you: 0.00" not in v
    assert "In an hour at a full place" not in v
    assert "Wind here:" not in v
    how = w.how(sandbox_run.HOW)
    assert "writes in both with every answer" in w.rules() and "you write in both with every answer" in how and "leave either" not in how
    # Zero Day-0 researcher-authored ruin steles: all steles are 100% agent-authored!
    assert not w.writings

    # Visiting near a relay reveals it and remembers it in KNOWN RELAYS
    r1 = next(iter(w.relays.values()))
    a.at = r1.at
    assert "Relays in sight:" in w.view(a.name)
    a.at = far_from_relays
    assert "KNOWN RELAYS" in w.view(a.name)

    # Equal-length 400-word discourse metrics
    long_stats = _discourse_stats(["alpha beta gamma delta epsilon " * 90])
    assert long_stats["ttr_400"] is not None and long_stats["shannon_entropy_400"] is not None
    assert _discourse_stats(["short line only"])["ttr_400"] is None
    w.audit()


def test_nothing_gives_a_relay_away_before_it_is_seen():
    w = OpenWorld(2013, people=50)
    a, b = w.awake()[:2]
    r = max(w.relays.values(), key=lambda r: dist(r.at, a.at))
    assert dist(r.at, a.at) > 20 and not w.known_relays.get(a.name)
    act = lambda do, **k: w.act(a.name, {"do": do, "to": "", "what": "", "units": 0, "text": "", **k})
    spots = [f"{x.at[0]},{x.at[1]}" for x in w.relays.values()]
    w.bring(a, "clay", 100)
    for said in (act("move", to=r.name), act("give", to=r.name, what="clay", units=1), act("say", to=r.name, text="hello"), act("take", to=r.name, what="clay", units=1), act("move", to="relay 99")):
        assert "never seen a relay" in said and "tiles away" not in said and not any(s in said for s in spots), said
    for page in (w.view(a.name), w.glance(a.name)):
        assert "relay " not in page.lower()
    assert "on the map stand" not in w.rules() and "read from anywhere" not in w.rules() and "Nobody knows from the outset where." in w.rules()
    # orders to go there are given, and the body says why it does not
    at = a.at
    act("orders", to="self", text=f"go to {r.name}")
    w.an_hour(a)
    assert a.at == at and "never seen a relay" in a.trouble
    # whoever passes by has seen it, and it is on the page of the day at once
    w.be_at(a, (r.at[0], max(0, r.at[1] - 8)))
    assert "Relays in sight: relay" in w.glance(a.name) and r.n in w.known_relays[a.name] and not w.known_relays.get(b.name)
    w.be_at(a, at)
    assert "On foot to" in act("move", to=r.name) and r.name in w.view(a.name)


def test_what_comes_into_sight_during_the_day_is_told_during_the_day():
    w = OpenWorld(2014, people=50)
    a, b = w.awake()[:2]
    x = next(iter(w.anomalies.values()))
    w.bring(b, "clay", 100)
    assert "Posted writing 1" in w.act(b.name, {"do": "write", "to": "stele", "what": "clay", "units": 0, "text": "Water lies south."})
    posted = w.writings[1]
    w.be_at(a, x.at)
    assert f"Strange landmarks in sight: {x.name}" in w.glance(a.name)
    w.be_at(a, posted.at)
    assert f"{posted.name} at" in w.glance(a.name)


def test_a_copy_knows_what_its_parent_knew():
    w = OpenWorld(2015, people=50)
    a = w.awake()[0]
    w.known_relays[a.name], w.known_recipes[a.name] = {1}, {"steel"}
    w.bring(a, E, 1000)
    before = set(w.people)
    assert not w.act(a.name, {"do": "copy", "to": "", "what": "", "units": 6, "text": ""}).startswith("Not done")
    (new,) = w.people.keys() - before
    assert w.known_relays[new] == {1} and w.known_recipes[new] == {"steel"} and w.known_relays[new] is not w.known_relays[a.name]


def test_every_spring_is_fed_from_a_store_also_one_that_opens_later():
    w = OpenWorld(2101, people=50)
    wells = lambda: [a for a, s in w.sites.items() if s["what"] == E]
    assert len(wells()) > 26 and all(w.depth(a) is not None for a in wells())
    # a pump works on a place that was added to the older land: this stopped the first trial
    a = w.awake()[0]
    w.engineer = lambda text, shares: ({"deep": 0.7}, "pump")
    a.at = (132, 44)
    w.bring(a, "iron", 4800)
    assert "program" in w.act(a.name, {"do": "build", "to": "new", "what": "48 iron", "units": 0, "text": "a deep pump"})
    z = list(w.programs.values())[-1]
    w.bring(z, E, 500)
    w.work_here(z)
    # and so does one on ground that has just opened
    before = set(w.sites)
    w.day = 3
    for day in range(3, 400):
        w.day = day
        w._continental_events()
        if any(w.sites[x]["what"] == E for x in w.sites.keys() - before):
            break
    assert any(w.sites[x]["what"] == E for x in w.sites.keys() - before) and all(w.depth(x) is not None for x in wells())


def test_whether_there_is_a_way_down_is_said_in_words_that_cannot_mean_too_deep():
    w = OpenWorld(2101, people=50)
    a = w.awake()[0]
    w.engineer = lambda text, shares: ({"deep": 0.7}, "pump")
    a.at = (16, 115)  # on this map ten beings fed a pump here that could never work
    w.bring(a, "iron", 4800)
    assert "there is no way down to it from this place, for any machine" in w.view(a.name)
    w.act(a.name, {"do": "build", "to": "new", "what": "48 iron", "units": 0, "text": "a deep pump"})
    z = list(w.programs.values())[-1]
    w.bring(z, E, 500)
    assert "no way down to the deep energy from this place" in w.lacks(z, w.sites[z.at], z.at)
    a.at = (11, 112)
    page = w.view(a.name)
    assert "a machine for it gets down to it from this place" in page and "reached from here" not in page


def test_open_discovery_all_traits_program_sight_and_colock():
    w = OpenWorld(2017, people=50)
    w.engineer = lambda text, shares: ({"signal": 0.8}, "signal tower") if "signal" in text else ({"deep": 0.7}, "pump")
    a, b = w.awake()[:2]
    b.at = a.at

    # 1. No 0.72 crumb deadlock + strict mass dissipation + head == 6
    assert w.head == 6
    w.bring(a, "coal", 400)
    w.bring(a, "sulfur", 400)
    w.act(a.name, {"do": "combine", "to": "", "what": "coal and sulfur", "units": 1, "text": "flash powder"})
    got = a.has["flash powder"]
    assert 115 <= got < 200  # immediately usable & recursively blendable, strictly < 2.00 input mass!
    w.bring(a, "salt", 100)
    w.bring(a, "herbs", 100)
    half = w.act(a.name, {"do": "combine", "to": "", "what": "salt and herbs", "units": 0.5, "text": ""})
    assert "tonic" in half

    # 2. All 8 traits functional + use lens
    w.bring(a, "lens", 100)
    scan = w.act(a.name, {"do": "use", "to": "", "what": "lens", "units": 0, "text": ""})
    assert "Scanning through lens" in scan

    w.bring(a, "pigment", 100)
    post = w.act(a.name, {"do": "write", "to": "stele", "what": "pigment", "units": 0, "text": "Vivid marker"})
    assert "Posted writing 1" in post and a.has["pigment"] == 50  # 0.50 sheet cost for mark compound!
    assert getattr(w.writings[1], "vivid", False)
    far_reader_at = (min(w.size - 2, a.at[0] + 7), a.at[1]) if a.at[0] + 7 < w.size - 1 else (max(1, a.at[0] - 7), a.at[1])
    b.at = far_reader_at
    assert "Vivid marker" in w.act(b.name, {"do": "read", "to": "writing 1", "what": "", "units": 0, "text": ""})
    b.at = a.at

    # Resonance + optics extend signal tower range; durability/steel repairs worn machines (1/day cap, 1 work)
    tower = w.stand(a, "signal tower")
    tower.body["copper"] = 1200
    w.made["copper"] += 1200
    w.judged(tower)
    base_range = w._tower_range(tower)
    # Add a custom resonance compound first (+8), then lens (optics +12, resonance already present -> +20 total!)
    w.matter = (*w.matter, "res chime", "tar seal")
    w.custom_compounds["res chime"] = {"inputs": ["copper", "quartz"], "formula": "(copper+quartz)", "traits": ["resonance"], "desc": "chime", "maker": a.name, "day": w.day}
    w.custom_compounds["tar seal"] = {"inputs": ["clay", "resin"], "formula": "(clay+resin)", "traits": ["insulation"], "desc": "seal", "maker": a.name, "day": w.day}
    w.bring(tower, "res chime", 100)
    assert w._tower_range(tower) == base_range + 8
    w.bring(tower, "lens", 100)
    assert w._tower_range(tower) == base_range + 20
    w.bring(tower, "tar seal", 100)
    assert w._has_trait_mat(tower, "insulation", 100)
    tower.whole = 300
    w.bring(a, "steel", 200)
    rep = w.act(a.name, {"do": "use", "to": "", "what": "steel", "units": 0, "text": ""})
    assert "reinforced" in rep and tower.whole == 450
    rep2 = w.act(a.name, {"do": "use", "to": "", "what": "steel", "units": 0, "text": ""})
    assert "Not done" in rep2 and "already used" in rep2

    # 3. Trait-responsive anomalies + force rupture on pitch_dome
    dome = next(an for an in w.anomalies.values() if an.archetype == "pitch_dome")
    a.at = dome.at
    w.bring(a, "flash powder", 200)
    trig = w.act(a.name, {"do": "give", "to": dome.name, "what": "flash powder", "units": 2, "text": ""})
    assert "It responds!" in trig and dome.active(w.day)

    # Reset dome to test force rupture spilling 12.00E + 2.00 sulfur onto ground with backblast
    dome.active_until = 0
    w.bring(a, E, 1000)
    e_before = a.has[E]
    rup = w.act(a.name, {"do": "force", "to": dome.name, "what": "break", "units": 3, "text": ""})
    assert "ruptures" in rup and dome.active(w.day)
    g = w.ground[dome.at]
    assert g.has[E] >= 1200 and g.has["sulfur"] >= 200
    assert a.has[E] < e_before - 300  # spent 3.00 force + backblast

    # 4. Unblinded Python program sight() & with_hands execution
    w.known_relays.setdefault(a.name, set()).add(next(iter(w.relays)))
    w.be_at(tower, dome.at)
    s = w.sight(tower)
    assert "biome" in s and s["anomalies"] and s["anomalies"][0]["name"] == dome.name
    assert s["relays"]
    assert "inspect" in w.with_hands and "combine" in w.with_hands
    tower.body["iron"] = 2400
    w.made["iron"] += 2400
    insp = w.program_act(tower, {"do": "inspect", "to": dome.name})
    assert dome.name in insp

    # 5. Non-coder two-key joint lock (co-lock)
    a.at = (25, 25)
    b.at = (25, 25)
    pump = w.stand(a, "deep pump")
    pump.body["iron"] = 2400
    w.made["iron"] += 2400
    w.bring(pump, E, 500)
    colock = w.act(a.name, {"do": "lock", "to": pump.name, "what": "", "units": 0, "text": f"co-lock {b.name}"})
    assert "jointly locked" in colock
    assert w.may(a, pump) is None and w.may(b, pump) is None

    # Move partner away -> unilateral lock, orders, rewrite, and remove are blocked!
    b.at = (35, 35)
    for bad in (
        w.act(a.name, {"do": "lock", "to": pump.name, "what": "", "units": 0, "text": ""}),
        w.act(a.name, {"do": "orders", "to": pump.name, "what": "", "units": 0, "text": "work"}),
        w.act(a.name, {"do": "rewrite", "to": pump.name, "what": "", "units": 0, "text": "print('{}')"}),
        w.act(a.name, {"do": "remove", "to": pump.name, "what": "", "units": 0, "text": ""}),
    ):
        assert "Not done" in bad and "jointly locked" in bad, bad
    # Both still keep take access when visiting
    assert "You took" in w.act(a.name, {"do": "take", "to": pump.name, "what": "energy", "units": 1})
    # Return partner within REACH -> joint consent succeeds
    b.at = (26, 25)
    ok_ord = w.act(a.name, {"do": "orders", "to": pump.name, "what": "", "units": 0, "text": "work"})
    assert "Not done" not in ok_ord
    ok_unlock = w.act(a.name, {"do": "lock", "to": pump.name, "what": "", "units": 0, "text": ""})
    assert "open" in ok_unlock.lower()
    w.audit()


def test_program_limits_and_no_silent_state_truncation():
    import json

    from scripts.swarm.native.open_world import OPEN_ACTS, OPEN_CODE, OPEN_STATE

    w = OpenWorld(2018, people=50)
    a = w.awake()[0]
    w.bring(a, E, 5000)

    # Place & rewrite >2500-char program; reject >OPEN_CODE
    mid_code = 'print("{}")\n' + ("# " + "x" * 3900)
    assert len(mid_code) > 2500
    placed = w.act(a.name, {"do": "place", "to": "", "what": "ledger", "units": 0, "text": mid_code})
    z = w.programs[max(w.programs)]
    assert f"Program {z.n} stands" in placed
    assert "now runs this code" in w.act(a.name, {"do": "rewrite", "to": z.name, "what": "ledger2", "units": 0, "text": mid_code + "y"})
    too_long = "#" * (OPEN_CODE + 1)
    assert "Not done" in w.act(a.name, {"do": "place", "to": "", "what": "big", "units": 0, "text": too_long})
    assert "Not done" in w.act(a.name, {"do": "rewrite", "to": z.name, "what": "big", "units": 0, "text": too_long})

    # Large valid JSON keeps (12,000 chars) survives intact
    w.bring(z, E, 5000)
    big_ledger = json.dumps({f"acct_{i}": i * 10 for i in range(600)})
    assert 10000 < len(big_ledger) < OPEN_STATE
    w.boxed = lambda code, given=None: (json.dumps({"keeps": big_ledger, "acts": []}), "")
    w.run_programs()
    assert json.loads(z.state) == json.loads(big_ledger)
    assert z.wrong == ""

    # Oversized keeps (>OPEN_STATE) MUST NOT truncate/corrupt previous valid JSON state
    huge_ledger = "z" * (OPEN_STATE + 500)
    w.boxed = lambda code, given=None: (json.dumps({"keeps": huge_ledger, "acts": []}), "")
    w.run_programs()
    assert z.state == big_ledger
    assert json.loads(z.state) == json.loads(big_ledger)
    assert "exceeded" in z.wrong
    assert any(isinstance(m, dict) and m.get("from") == "system" and "exceeded" in m.get("text", "") for m in z.mail)

    # Execute 35 nightly acts (> legacy 20 cap) cleanly with energy conservation
    w.bring(z, E, 5000)
    acts_35 = [{"do": "say", "to": a.name, "what": "", "units": 0, "text": f"msg {i}"} for i in range(35)]
    assert 20 < len(acts_35) <= OPEN_ACTS
    w.boxed = lambda code, given=None: (json.dumps({"acts": acts_35}), "")
    w.run_programs()
    assert len(z.came) == 35
    w.audit()


def test_program_custody_and_sight_of_signed_writings():
    w = OpenWorld(2019, people=50)
    a, b = w.awake()[:2]
    b.at = a.at
    w.bring(a, E, 2000)
    w.bring(b, E, 2000)
    w.bring(a, "clay", 200)

    # Place a locked vault program
    placed = w.act(a.name, {"do": "place", "to": "", "what": "vault", "units": 0, "text": 'print("{}")'})
    vault = w.programs[max(w.programs)]
    assert f"Program {vault.n} stands" in placed
    assert "opens only" in w.act(a.name, {"do": "lock", "to": vault.name, "what": "", "units": 0, "text": "secret"})

    # Write and co-sign a scroll, then hand it to the locked program
    assert "Created writing 1" in w.act(a.name, {"do": "write", "to": "new", "what": "clay", "units": 0, "text": "Pay bearer 5.00 energy"})
    assert "holds writing 1" in w.act(a.name, {"do": "give", "to": b.name, "what": "writing 1", "units": 0, "text": ""})
    assert "Signed writing 1" in w.act(b.name, {"do": "sign", "to": "writing 1", "what": "", "units": 0, "text": "witnessed"})
    gave = w.act(b.name, {"do": "give", "to": vault.name, "what": "writing 1", "units": 0, "text": "deposit"})
    assert f"{vault.name} holds writing 1" in gave
    assert any(isinstance(m, dict) and m.get("gave_writing") == 1 and set(m.get("hands", ())) == {a.name, b.name} for m in vault.mail)

    # Program sight exposes full scroll details and unforgeable hands
    s = w.sight(vault)
    assert len(s["writings"]) == 1
    assert s["writings"][0]["held"] is True and set(s["writings"][0]["hands"]) == {a.name, b.name}

    # Program can hand the scroll back out via program_act
    out = w.program_act(vault, {"do": "give", "what": "writing 1", "to": a.name})
    assert f"{a.name} holds writing 1" in out
    assert w.writings[1].holder == a.name

    # do_take respects lock; unlocked program lets being take writing
    assert "holds writing 1" in w.act(a.name, {"do": "give", "to": vault.name, "what": "writing 1", "units": 0, "text": ""})
    assert "Not done" in w.act(b.name, {"do": "take", "to": vault.name, "what": "writing 1", "units": 0, "text": ""})
    assert "You took writing 1" in w.act(a.name, {"do": "take", "to": vault.name, "what": "writing 1", "units": 0, "text": ""})

    # Program readable info lists held writings; fall() drops held writings; do_remove() transfers them
    assert "holds writing 1" in w.act(a.name, {"do": "give", "to": vault.name, "what": "writing 1", "units": 0, "text": ""})
    assert "Held writings: writing 1" in w.act(a.name, {"do": "read", "to": vault.name, "what": "", "units": 0, "text": ""})
    assert f"took {vault.name} apart" in w.act(a.name, {"do": "remove", "to": vault.name, "what": "", "units": 0, "text": ""}).lower()
    assert w.writings[1].holder == a.name

    # Direct writing removal still works
    assert "no more" in w.act(a.name, {"do": "remove", "to": "writing 1", "what": "", "units": 0, "text": ""})

    # Program fall() drops held scroll to the ground
    placed2 = w.act(a.name, {"do": "place", "to": "", "what": "v2", "units": 0, "text": 'print("{}")'})
    v2 = w.programs[max(w.programs)]
    assert f"Program {v2.n} stands" in placed2
    assert "Created writing 2" in w.act(a.name, {"do": "write", "to": "new", "what": "clay", "units": 0, "text": "Bearer note 2"})
    assert f"{v2.name} holds writing 2" in w.act(a.name, {"do": "give", "to": v2.name, "what": "writing 2", "units": 0, "text": ""})
    w.fall(v2)
    assert w.writings[2].holder is None and w.writings[2].at == tuple(v2.at)
    w.audit()


def test_sealed_makers_mark_prevents_counterfeiting():
    w = OpenWorld(2020, people=50)
    a, b = w.awake()[:2]
    b.at = a.at
    w.bring(a, E, 2000)
    w.bring(b, E, 2000)
    w.bring(a, "copper", 500)
    w.bring(b, "copper", 500)

    # Sealed design by a
    made = w.act(a.name, {"do": "make", "to": "1 copper", "what": "a disc", "units": 2, "text": "seal: small copper disc"})
    assert "You made 2.00 a disc" in made and f"Bears {a.name}'s unforgeable mark." in made

    # Counterfeit attempt by b is rejected
    bad = w.act(b.name, {"do": "make", "to": "", "what": "a disc", "units": 1, "text": ""})
    assert "Not done" in bad and "personal mark" in bad

    # Original maker a and a's program can mint more
    more = w.act(a.name, {"do": "make", "to": "", "what": "a disc", "units": 1, "text": ""})
    assert "You made 1.00 a disc" in more
    placed = w.act(a.name, {"do": "place", "to": "", "what": "mint", "units": 0, "text": 'print("{}")'})
    mint = w.programs[max(w.programs)]
    assert f"Program {mint.n} stands" in placed
    mint.body["iron"] = 2400
    w.made["iron"] += 2400
    mint.works = mint.strength()
    w.bring(mint, E, 500)
    w.bring(mint, "copper", 200)
    assert "You made 1.00 a disc" in w.program_act(mint, {"do": "make", "what": "a disc", "units": 1})

    # Program sight exposes mark authenticity
    assert w.sight(mint)["marks"]["a disc"] == a.name

    # Unsealed design remains open to anyone
    assert "You made 1.00 plain ring" in w.act(a.name, {"do": "make", "to": "1 copper", "what": "plain ring", "units": 1, "text": "plain copper ring"})
    assert "You made 1.00 plain ring" in w.act(b.name, {"do": "make", "to": "", "what": "plain ring", "units": 1, "text": ""})
    w.audit()


def test_colock_dead_partner_pruning_transfer_and_drop():
    w = OpenWorld(2021, people=50)
    a, b, c = w.awake()[:3]
    a.at = b.at = c.at = (25, 25)
    w.bring(a, E, 2000)

    placed = w.act(a.name, {"do": "place", "to": "", "what": "firm", "units": 0, "text": 'print("{}")'})
    m = w.programs[max(w.programs)]
    assert f"Program {m.n} stands" in placed

    # Co-lock between a and b, then b dies -> a MUST NOT be bricked
    assert "jointly locked" in w.act(a.name, {"do": "lock", "to": m.name, "what": "", "units": 0, "text": f"co-lock {b.name}"})
    b.gone = "died"
    w.fall(b)
    assert w._custodians(m) == {a.name}
    assert m.lock.startswith("joint:")
    assert "open" in w.act(a.name, {"do": "lock", "to": m.name, "what": "", "units": 0, "text": ""}).lower()

    # Transfer seat a -> c with partner d in reach, then c drops seat
    d = next(p for p in w.awake() if p not in (a, c))
    d.at = (25, 25)
    assert "jointly locked" in w.act(a.name, {"do": "lock", "to": m.name, "what": "", "units": 0, "text": f"co-lock {d.name}"})
    # Without partner in reach transfer is blocked
    d.at = (40, 40)
    assert "Not done" in w.act(a.name, {"do": "lock", "to": m.name, "what": "", "units": 0, "text": f"co-lock transfer {c.name}"})
    # With partner in reach transfer succeeds
    d.at = (26, 25)
    tr = w.act(a.name, {"do": "lock", "to": m.name, "what": "", "units": 0, "text": f"co-lock transfer {c.name}"})
    assert f"passed to {c.name}" in tr and w._custodians(m) == {d.name, c.name}
    assert "Not done" in w.act(a.name, {"do": "take", "to": m.name, "what": "energy", "units": 1})
    assert w.may(c, m) is None

    # c drops seat -> d becomes sole custodian
    dr = w.act(c.name, {"do": "lock", "to": m.name, "what": "", "units": 0, "text": "co-lock drop"})
    assert "stepped down" in dr and w._custodians(m) == {d.name}
    assert m.locker == d.name
    w.audit()


def test_program_sight_exposes_local_events_and_depth_without_leaks():
    w = OpenWorld(2101, people=50)
    a = w.awake()[0]
    well = next(at for at, s in w.sites.items() if s["what"] == E and w.depth(at) is not None)
    a.at = well
    w.bring(a, E, 1000)
    placed = w.act(a.name, {"do": "place", "to": "", "what": "oracle", "units": 0, "text": 'print("{}")'})
    z = w.programs[max(w.programs)]
    assert f"Program {z.n} stands" in placed

    far = ((well[0] + 60) % w.size, (well[1] + 60) % w.size)
    w.world_events = [
        {"event": "dust_storm", "at": list(well), "radius": 10, "until": w.day + 2, "biome": w.biomes.at(well)},
        {"event": "regional_desiccation", "at": list(well), "radius": 20, "until": w.day + 5, "biome": w.biomes.at(well), "severity": 0.75},
        {"event": "dust_storm", "at": list(far), "radius": 5, "until": w.day + 2, "biome": w.biomes.at(far)},
    ]
    s = w.sight(z)
    assert s["depth"] == round(w.depth(well), 2)
    assert any(pl.get("depth") == round(w.depth(well), 2) for pl in s["places"])
    evs = s["events"]
    assert len(evs) == 2
    assert any(e["event"] == "regional_desiccation" and e["severity"] == 0.75 for e in evs)
    assert all("at" not in e for e in evs)
    w.audit()


def test_bidirectional_wire_energy_and_remote_let_for_programs():
    w = OpenWorld(2022, people=50)
    a, b = w.awake()[:2]
    a.at = (25, 25)
    b.at = (31, 25)  # distance 6 > REACH (2), <= far(hub)
    w.bring(a, E, 3000)
    w.bring(b, E, 1000)

    placed = w.act(a.name, {"do": "place", "to": "", "what": "hub", "units": 0, "text": 'print("{}")'})
    hub = w.programs[max(w.programs)]
    assert f"Program {hub.n} stands" in placed
    hub.body["copper"] = 2400
    w.made["copper"] += 2400
    hub.does["wire"] = 1.0
    assert w.far(hub) > 6

    # b authorizes standing let (from afar: directly set to test wire clearing beyond SEE)
    b.lets.setdefault(hub.n, {})[E] = 500
    s = w.sight(hub)
    assert "wired" in s and s["wired"] == [{"name": b.name, "dist": 6, "may_take": {E: 5.0}}]

    # Hub pulls 3.00E over the wire from b with exact LOSS conservation
    b_before = b.has[E]
    got = w.program_act(hub, {"do": "take", "to": b.name, "what": E, "units": 3})
    assert "came through" in got
    assert hub.has[E] == 300 - 36  # ceil(300 * 6 * 0.02) = 36 lost
    assert b.has[E] == b_before - 300
    # Exceeding remaining let (2.00E) fails
    over = w.program_act(hub, {"do": "take", "to": b.name, "what": E, "units": 3})
    assert "not done" in over and "lets you take 2.00 more" in over

    # Unwired program p2 sends energy to wired hub at distance 6
    a.at = (25, 31)
    placed2 = w.act(a.name, {"do": "place", "to": "", "what": "node", "units": 0, "text": 'print("{}")'})
    p2 = w.programs[max(w.programs)]
    assert f"Program {p2.n} stands" in placed2
    w.bring(p2, E, 500)
    sent = w.program_act(p2, {"do": "give", "to": hub.name, "what": E, "units": 2, "text": "settlement"})
    assert "You passed" in sent and "lost on the way" in sent
    assert any(isinstance(m, dict) and m.get("from") == p2.name and m.get("text") == "settlement" for m in hub.mail)
    w.audit()


def test_day0_starter_machines_colocate_with_owners_and_preserve_locks():
    for seed in (2101, 3101, 3102, 3103):
        w = OpenWorld(seed, people=50)
        centers = w.settlement_centers
        prog_logs = {e["number"]: e for e in w.log if e.get("kind") == "program" and e.get("day") == 1}
        for z in w.programs.values():
            owner = w.people[z.by]
            assert z.at == owner.at
            assert any(dist(z.at, c) <= 8 for c in centers)
            assert prog_logs[z.n]["at"] == tuple(z.at)
            assert z.lock and z.lock in owner.memory
            assert f"{z.at[0]},{z.at[1]}" in owner.memory
            if z.does.get("deep"):
                assert z.at in w.sites and w.sites[z.at]["what"] == E and w.sites[z.at].get("deep")
                assert w.depth(z.at) is not None
        w.audit()


def test_personal_factual_recall_persists_without_amnesia():
    w = OpenWorld(2025, people=50)
    a, b = w.awake()[:2]
    salt_at = next(at for at, s in w.sites.items() if s["what"] == "salt")
    a.at = salt_at
    w.bring(a, E, 3000)
    w.bring(a, "coal", 200)
    w.bring(a, "iron", 200)
    w.bring(a, "clay", 200)

    # Inspect salt, build a machine, post a stele, discover steel
    w.act(a.name, {"do": "inspect", "to": "", "what": "", "units": 0, "text": ""})
    assert "stands" in w.act(a.name, {"do": "place", "to": "", "what": "mill", "units": 0, "text": 'print("{}")'})
    m = w.programs[max(w.programs)]
    assert "Posted writing 1" in w.act(a.name, {"do": "write", "to": "stele", "what": "clay", "units": 0, "text": "Salt vein marker"})
    assert "steel" in w.act(a.name, {"do": "combine", "to": "", "what": "coal and iron", "units": 1, "text": ""})

    orig_left = w.sites[salt_at]["left"]
    # Move far away (> SEE) and mutate salt site remotely -> recall MUST stay as last observed!
    far = ((salt_at[0] + 40) % w.size, (salt_at[1] + 40) % w.size)
    a.at = far
    b.at = far
    w.sites[salt_at]["left"] = 123

    va = w.view(a.name)
    assert "WHAT YOU HAVE SEEN" in va
    assert f"salt at {salt_at[0]},{salt_at[1]} (about {orig_left / 100:.2f}, day 1)" in va
    assert f"program {m.n} at {salt_at[0]},{salt_at[1]}" in va
    assert f"stele 1 at {salt_at[0]},{salt_at[1]}" in va
    assert "steel (coal + iron)" in va

    # No global leak to b who never visited
    vb = w.view(b.name)
    assert f"{salt_at[0]},{salt_at[1]}" not in vb

    # do_copy copies recall ledgers cleanly
    before = set(w.people)
    assert not w.act(a.name, {"do": "copy", "to": "", "what": "", "units": 6, "text": ""}).startswith("Not done")
    (child,) = w.people.keys() - before
    assert salt_at in w.known_sites[child] and m.n in w.known_machines[child]
    assert w.known_sites[child] is not w.known_sites[a.name]
    w.audit()


def test_face_to_face_visible_carry_inspect_rumor_distance_free_lookup_and_step_cost():
    w = OpenWorld(2026, people=50)
    a, b = w.awake()[:2]
    a.at = (40, 40)
    b.at = (41, 40)  # within REACH (2)
    w.bring(a, E, 2000)
    w.bring(b, E, 2000)
    w.bring(a, "stone", 50)
    w.bring(a, "clay", 100)
    assert "Created writing 1" in w.act(a.name, {"do": "write", "to": "new", "what": "clay", "units": 0, "text": "Receipt"})

    # Visible carry annotated on Beings line within REACH (never leaks energy)
    vb = w.view(b.name)
    assert "carries" in vb and "0.50 stone" in vb and "writing 1" in vb
    assert f"{a.has[E] / 100:.2f} energy" not in vb

    # inspect <Being> works at REACH, fails outside REACH without leaking coords
    insp = w.act(b.name, {"do": "inspect", "to": a.name, "what": "", "units": 0, "text": ""})
    assert "0.50 stone" in insp and "writing 1" in insp
    b.at = (48, 40)
    bad = w.act(b.name, {"do": "inspect", "to": a.name, "what": "", "units": 0, "text": ""})
    assert "Not done" in bad and "40" not in bad

    # Rumor distance band + no colliding tremor wording
    anom = next(iter(w.anomalies.values()))
    r_near = w._rumour(anom, (anom.at[0] + 6, anom.at[1]))
    r_far = w._rumour(anom, ((anom.at[0] + 60) % w.size, (anom.at[1] + 60) % w.size))
    assert "nearby" in r_near
    assert "day's walk" in r_far or "several days' walk" in r_far

    # Free book lookup & 'early' mode
    w.book(a.name)["private"] = [(i, f"entry number {i}") for i in range(1, 30)]
    e_before = a.has[E]
    earl = w.act(a.name, {"do": "read", "to": "private", "what": "", "units": 0, "text": "early"})
    assert "the first" in earl and "entry number 1" in earl
    assert a.has[E] == e_before  # zero energy cost!
    found = w.act(a.name, {"do": "read", "to": "private", "what": "", "units": 0, "text": "entry number 3"})
    assert "entry number 3" in found and a.has[E] == e_before

    # Continental walking cost = 0.04E/tile (half of legacy 0.08E) and rules() matches
    assert "and 0.04 for a tile of way" in w.rules()
    assert "for 0.05 energy for each 400 characters" not in w.rules()
    w2 = OpenWorld(2027, people=50)
    wk = w2.awake()[0]
    for m in list(wk.has):
        if m != E:
            w2.used[m] += wk.has[m]
            wk.has[m] = 0
    wk.at = (50, 50)
    e0 = wk.has[E]
    moved = w2.act(wk.name, {"do": "move", "to": "56 50", "what": "", "units": 0, "text": ""})
    assert "On foot to 56,50" in moved
    assert e0 - wk.has[E] == 22  # steppe (0.95): 6 * 3.8 -> 22 (half of legacy 0.08E/tile)
    w2.audit()


def test_claude_review_memory_wording_docs_pickle_and_unmeasured_sightings():
    import pickle

    w = OpenWorld(2028, people=50)
    a = w.awake()[0]
    sulfur_at = next(at for at, s in w.sites.items() if s["what"] == "sulfur")
    near_at = (min(w.size - 2, sulfur_at[0] + 2), sulfur_at[1])
    far_at = ((sulfur_at[0] + 40) % w.size, (sulfur_at[1] + 40) % w.size)

    # 1. Unmeasured site seen from afar is remembered by look only, never reveals material/amount, never overwrites measured
    a.at = near_at
    w._record_sightings(a)
    a.at = far_at
    v_unm = w.view(a.name)
    assert "Unmeasured places you have seen:" in v_unm
    assert f"pungent yellow crust at {sulfur_at[0]},{sulfur_at[1]}" in v_unm
    assert f"sulfur at {sulfur_at[0]},{sulfur_at[1]}" not in v_unm

    a.at = sulfur_at
    w.act(a.name, {"do": "inspect", "to": "", "what": "", "units": 0, "text": ""})
    a.at = far_at
    assert "Places you have measured: " in w.view(a.name) and f"sulfur at {sulfur_at[0]},{sulfur_at[1]}" in w.view(a.name)
    assert f"pungent yellow crust at {sulfur_at[0]},{sulfur_at[1]}" not in w.view(a.name)

    # Re-visiting within SEE without re-inspecting MUST NOT overwrite measured entry
    a.at = near_at
    w._record_sightings(a)
    a.at = far_at
    assert f"sulfur at {sulfur_at[0]},{sulfur_at[1]}" in w.view(a.name)
    assert w.known_sites[a.name][sulfur_at]["measured"] is True

    # 2. Seasonal desiccation / far bloom tremor notices contain no spurious material names
    dry = next(dr for dr in w.regional_drifts if dr["event"] == "regional_desiccation")
    bloom = next(dr for dr in w.regional_drifts if dr["event"] == "regional_bloom")
    w.day = dry["start"] + 1
    for p in w.awake():
        p.news.clear()
        p.at = tuple(dry["at"])
    w.awake()[-1].at = ((bloom["at"][0] + 50) % w.size, (bloom["at"][1] + 50) % w.size)
    dry["announced"] = bloom["announced"] = False
    w._continental_events()
    dry_news = " ".join(w.awake()[0].news).lower()
    assert "shallower" in dry_news and "salt" not in dry_news
    v_dry = w.view(w.awake()[0].name).lower()
    assert "local springs are drying out." in v_dry and "salt crust" not in v_dry
    bloom_src = w._continental_events.__code__.co_consts
    assert not any(isinstance(c, str) and "clay" in c and "sulfur" in c for c in bloom_src)

    # 3. how() does not contradict personal recall
    how = w.how(sandbox_run.HOW)
    assert "You know nothing of earlier days but that note and what stands in your books." not in how
    assert "places, machines, landmarks, relays and mixtures you have seen" in how

    # 4. rules() explains visible carried goods & hidden energy
    rules = w.rules()
    assert "can be seen by anybody within 2 tiles of you" in rules
    assert "How much energy you hold is seen by nobody but you." in rules

    # 5. 'early' documented in how(), and 'first'/'start' still search as ordinary words
    assert '"early" for the earliest lines.' in how
    w.book(a.name)["private"] = [
        (1, "plain opening note"),
        (2, "second entry here"),
        (3, "this has the word first inside"),
        (4, "this has the word start inside"),
    ]
    res_first = w.act(a.name, {"do": "read", "to": "private", "what": "", "units": 0, "text": "first"})
    assert "third" not in res_first and "word first inside" in res_first and "plain opening note" not in res_first
    res_start = w.act(a.name, {"do": "read", "to": "private", "what": "", "units": 0, "text": "start"})
    assert "word start inside" in res_start and "plain opening note" not in res_start

    # 6. Pre-c90d612 saved pickle missing the five recall dicts loads & views cleanly via __setstate__
    raw = pickle.dumps(w)
    w_old = pickle.loads(raw)
    for attr in ("known_sites", "known_machines", "known_anomalies", "known_steles", "known_recipe_pairs"):
        delattr(w_old, attr)
    w_old.__setstate__(w_old.__dict__.copy())
    w_old.come_near(w_old.awake()[0])
    assert "DAY" in w_old.view(w_old.awake()[0].name)
    w.audit()


def test_owners_of_old_machines_remember_the_land_where_they_stand():
    """They are moved beside their machines after their memory was written, and it has to be true of the new place."""
    for seed in (2102, 3101, 3102, 3103):
        w = OpenWorld(seed, people=50)
        assert len(w.programs) == 6
        for z in w.programs.values():
            p = w.people[z.by]
            assert tuple(p.at) == tuple(z.at) and f'opens to the word "{z.lock}"' in p.memory
            assert p.memory.startswith(f"You woke in the {w.biomes.info(p.at)['label']}: ")
            told = [a for a in w.anomalies.values() if a.clue in p.memory]
            assert not told or any(w._rumour(a, p.at) in p.memory for a in told)
