from collections import Counter

from scripts.swarm.native.homes import Homes, scripted


def first(w, swarm=0):
    return w.body(list(w.swarms.values())[swarm])


def test_every_quarter_has_the_same_shifts_however_they_are_packed():
    for spots in (2, 8, 16):
        w = Homes(5, spots=spots)
        shifts, sites = Counter(), Counter()
        for s in w.sites.values():
            assert w.quarter(s.at) == w.ground.index(s.kind)
            shifts[s.kind] += s.slots
            sites[s.kind] += 1
        assert set(shifts.values()) == {32} and set(sites.values()) == {spots} and len({s.at for s in w.sites.values()}) == 4 * spots


def test_packing_does_not_change_what_full_use_wears_off():
    left = {}
    for spots in (2, 8, 16):
        w = Homes(5, spots=spots)
        s = w.sites[1]
        for _ in range(s.slots):
            w.worn(s)
        left[spots] = round(w.fill[1], 6)
    assert len(set(left.values())) == 1


def test_no_member_goes_far_from_home_until_it_lives_alone():
    w = Homes(5, reach=3)
    p = first(w)[0]
    home = w.homes[p.swarm.name]
    step = 1 if home[0] < w.size // 2 else -1
    near, far = (home[0] + 3 * step, home[1]), (home[0] + 4 * step, home[1])
    w.act(p.name, {"move": f"{far[0]} {far[1]}"}, 1.0)
    assert p.at == home and "tiles from home" in w.log[-1]["why"]
    w.act(p.name, {"move": f"{near[0]} {near[1]}"}, 1.0)
    w.act(p.name, {"leave": "alone"}, 1.0)
    w.act(p.name, {"move": f"{far[0]} {far[1]}"}, 1.0)
    assert p.at == far and w.homes[p.swarm.name] == near


def test_work_takes_dun_and_nobody_acts_without_thinking():
    w = Homes(5)
    p = first(w)[0]
    s = next(iter(w.sites.values()))
    p.at = s.at
    before = p.has["dun"]
    w.act(p.name, {"work": 1}, 1.0)
    assert before - p.has["dun"] == 30 and w.work
    for t in ("amber", "blue", "chalk", "dun"):
        w.add(p, t, -p.has[t])
    w.act(p.name, {"note": "still here"}, 1.0)
    assert p.note == "" and w.log[-2]["kind"] == "dull"


def test_scripts_swap_through_the_engine_and_only_when_told():
    w = Homes(1, reach=3)
    scripted(w, days=8, trade=True)
    kinds = Counter(r["kind"] for r in w.log)
    assert kinds["offer"] and kinds["trade"]
    w = Homes(1, reach=3)
    scripted(w, days=8)
    assert not any(r["kind"] in ("offer", "trade") for r in w.log)


def test_games_with_models_stop_resume_and_score(tmp_path, monkeypatch):
    import json

    from scripts.swarm.native import homes_run as run

    calls, broken = Counter(), {"on": True}

    def talker(model, ledger, folder):
        def ask(payload):
            calls[model] += 1
            if broken["on"] and sum(calls.values()) > 300:
                raise RuntimeError("HTTP 402")
            view = payload["messages"][1]["content"]
            x = {"work": 1, "offers": [{"to": "anyone", "give": [{"what": "amber", "units": 1}], "want": [{"what": "dun", "units": 1}], "times": 1, "note": ""}], "answers": [1] if "offer 1 by" in view else []}
            return {"content": json.dumps(x), "tokens": 400}

        return ask

    class Ledger:
        def __init__(self, *a):
            pass

        def total(self):
            return 0.0

    monkeypatch.setattr(run.hr, "OUT", tmp_path)
    monkeypatch.setattr(run.hr.cr, "Talker", talker)
    monkeypatch.setattr(run.hosted, "Ledger", Ledger)
    monkeypatch.setattr(run, "left", lambda: None)
    monkeypatch.setattr(run, "SEEDS", range(301, 303))
    monkeypatch.setattr(run, "DAYS", 3)
    monkeypatch.setattr(run, "ROOT", tmp_path)
    (tmp_path / "outputs/native").mkdir(parents=True)
    run.go()
    assert "unfinished" in run.score()
    broken["on"] = False
    run.go()
    n = sum(calls.values())
    run.go()
    assert sum(calls.values()) == n and len({calls[m] > 0 for m in run.MODELS}) == 1
    got = run.score()
    assert got["means"]["near-2"]["offers"] == 144 and got["means"]["near-8"]["awake"] == 1.0


def test_what_is_offered_can_be_set_aside():
    w = Homes(4, reach=10, hold=True)
    a, b = w.alive()[:2]
    p, q = w.body(a)[0], w.body(b)[0]
    q.at = p.at
    offer = {"to": "anyone", "give": [{"what": "amber", "units": 5}], "want": [{"what": "dun", "units": 1}], "times": 2, "note": ""}
    w.act(p.name, {"offers": [offer, offer | {"times": 20}]}, 1.0)
    assert a.has["amber"] == 2000 and len(w.offers) == 1 and "set aside" in w.log[-1]["why"]  # the second was more than it holds
    w.end_day()
    w.audit()
    give = w.offers[1]["give"]["amber"]
    assert 460 < give < 500  # it loses as much as the store does
    a.has["amber"], gone = 0, a.has["amber"]
    w.total["amber"] -= gone
    amber, dun = b.has["amber"], a.has["dun"]
    w.act(q.name, {"answers": [1]}, 1.0)
    assert b.has["amber"] == amber + give and a.has["dun"] == dun + 100 and a.has["amber"] == 0
    w.audit()
    real, w.freight = w.freight, lambda x, y: 10**9
    w.act(q.name, {"answers": [1]}, 1.0)
    assert b.has["amber"] == amber + give and a.has["amber"] == 0 and w.offers[1]["left"] == 1
    w.freight = real
    w.act(p.name, {"withdraw": [1]}, 1.0)
    assert a.has["amber"] > 0 and "held" not in w.offers[1]
    w.audit()
    w.act(p.name, {"offers": [offer | {"give": [{"what": "chalk", "units": 5}]}]}, 1.0)
    assert w.offers[2]["held"]["chalk"] == 1000
    for _ in range(6):
        w.end_day()
    assert "held" not in w.offers[2]
    assert "set aside" in w.rules() and "set aside" not in Homes(4).rules()


def test_members_can_act_one_after_another(tmp_path):
    import json

    from scripts.swarm.native import homes_run as run

    w = run.Watched(4, **run.SMALL, reach=3, spots=2, turns=True)
    seen = {}

    def ask(payload):
        view = payload["messages"][1]["content"]
        name = view.split("You are ")[1].split(",")[0]
        if w.day == 1:
            seen[name] = view
        x = {"compose": [{"a": "amber", "b": "blue", "units": 2, "name": "x"}], "offers": [{"to": "anyone", "give": [{"what": "dun", "units": 1}], "want": [], "times": 1, "note": ""}]}
        return {"content": json.dumps(x), "tokens": 400}

    run.play_turns(w, dict.fromkeys(run.MODELS, ask), 2, lambda: None)
    s = next(iter(w.swarms))
    mine = sorted((v for n, v in seen.items() if n.startswith(s + "-")), key=lambda v: int(v.split("Of your swarm, ")[1].split()[0]))
    assert [int(v.split("Of your swarm, ")[1].split()[0]) for v in mine] == list(range(12))
    assert " 30.00 amber" in mine[0].replace("- ", " ") and "joined" not in mine[0].split("Of your swarm")[1]
    last = mine[-1].split("Of your swarm")[1]
    assert last.count("joined 2.00 amber") == 11 and last.count("offered 1.00 dun") == 11 and "- 8.00 amber" in mine[-1]
    assert "one after another" in w.rules() and "at the same time" not in w.rules() and "one after another" not in Homes(4).rules() and "Of your swarm," not in Homes(4).view(next(iter(Homes(4).people)))
    w.audit()
