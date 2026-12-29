from scripts.swarm.native import whole_record


def test_thoughts_and_costs_stay_out_and_nothing_else_does():
    look = {"day": 1, "kind": "look", "by": "Ada", "look": 1, "tokens": 9, "cost": 0.1, "think": "I am poor", "read": True, "lost": None}
    say = {"day": 1, "kind": "say", "by": "Ada", "to": "all", "text": "hello"}
    game = {"name": "g", "seed": 1, "days": 1, "panel": {"m": ["low", 1, 9]}, "minds": {"Ada": "m"}, "designs": {}, "log": [look, say]}
    out = whole_record.plain(game)
    assert out["log"] == [{"day": 1, "kind": "look", "by": "Ada", "look": 1, "read": True, "lost": None}, say]
    assert "panel" not in out and out["models"] == {"m": 1} and look["think"] == "I am poor"
