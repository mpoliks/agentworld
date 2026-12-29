import pickle

from scripts.swarm.native.regions import METAL, Machine, Regions, dist


def one(**more):
    w = Regions(5, people=4, size=16, **more)
    p = w.awake()[0]
    p.at = next(at for at, s in w.sites.items() if s["what"] == "energy" and s["deep"])
    w.sites[p.at]["left"] = 4000
    return w, p


def test_energy_leaks_unless_there_is_salt_which_is_used_up():
    w, p = one(raw=1)
    w.act(p.name, {"do": "gather"})
    assert w.log[-1]["got"] == 100 and w.log[-1]["lost"] == 200
    w.bring(p, "salt", 150)
    w.act(p.name, {"do": "gather"})
    assert w.log[-1]["got"] == 300 and p.has["salt"] == 50
    w.end_day()  # the books are checked there


def test_hands_get_better_with_use_and_forget():
    w, p = one()
    assert w.hands(p, "energy") == 0.2
    for _ in range(3):
        w.act(p.name, {"do": "gather"})
    after = w.hands(p, "energy")
    w.end_day()
    assert 0.2 < w.hands(p, "energy") < after and w.hands(p, "salt") == 0.2
    assert f"your hands get {round(100 * w.hands(p, 'energy'))}% of energy, 20% of anything else" in w.view(p.name)


def test_ways_take_work():
    w, p = one()
    p.at = (0, 0)
    assert w.act(p.name, {"do": "move", "to": "0 3"}) and p.works == 1
    assert w.act(p.name, {"do": "move", "to": "0 4"}) and p.works == 1, "the fourth tile belongs to the second piece"
    assert "take" in w.act(p.name, {"do": "move", "to": "0 7"}) or p.at == (0, 4)


def test_a_body_without_metal_does_not_work():
    w, p = one()
    w.act(p.name, {"do": "place", "what": "x", "text": "print(1)"})
    z = w.programs[1]
    assert isinstance(z, Machine)
    z.body.update(clay=3600, stone=3600)
    assert z.strength() == 0
    z.body.update(metal=METAL * 2)
    assert z.strength() == 2 and pickle.loads(pickle.dumps(w)).programs[1].strength() == 2


def test_the_regions_are_apart_and_hold_most_of_their_kind_only_when_they_pull():
    def near(pull):
        kinds = {"salt": [], "metal": []}
        for seed in range(12):
            w = Regions(seed, pull=pull)
            assert len(w.sites) == 45 + 25
            for at, s in w.sites.items():
                if s["what"] in kinds:
                    kinds[s["what"]].append(dist(at, w.centres[s["what"]]) <= 7)
        return {k: sum(v) / len(v) for k, v in kinds.items()}

    assert min(near(0.7).values()) > 0.6 and max(near(0).values()) < 0.45


def test_the_rules_state_the_facts_and_say_nothing_of_regions_or_trade():
    text = Regions(1).rules()
    assert "uses up 1.00 salt" in text and "at least 8.00 of it metal" in text and "up to 5 times" in text
    assert not [t for t in ("trade", "price", "market", "swap", "lie thick", "salt region") if t in text.lower()]
