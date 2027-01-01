"""Small offline regression tests. No models or filesystem writes."""
from scripts.swarm.native import crews_check as c
from scripts.swarm.native import crews_thinking as t


def test_fee_restored_and_windows(monkeypatch):
    base = c.CrewsGround

    class Fake:
        def __init__(self):
            self.day = 31
            self.people = list(range(50))
            self.log = [{"kind": "build", "day": d, "units": d} for d in [1, 10, 11, 20, 21, 30]]
            self.log.append({"kind": "give", "day": 10, "units": 300})
            self.uses = {"thinking": 45}
            self.used = {c.E: 100}

    def play(job):
        assert c.THINK == 45 and job == (5101, "crew", False, 30)
        c.CrewsGround()
        return {"some": list(range(6)), "machines": list(range(1, 31)), "awake": [1]}

    monkeypatch.setattr(c, "CrewsGround", Fake)
    monkeypatch.setattr(c, "play", play)
    _, row = t.simulate(5101, 45)
    assert c.THINK == 75 and c.CrewsGround is Fake and c.CrewsGround is not base
    assert row["built"] == [0.11, 0.31, 0.51]
    assert row["machines"] == [10, 20, 30]
    assert row["late"] == 0.82 and row["all"] == 0.93
    assert row["thinking_share"] == 0.45


def test_paired_contrasts():
    rows = [
        {"seed": s, "fee_hundredths": f, "built": [0, s, 75 - f], "machines": [1, 1, 1],
         "late": s + 75 - f, "all": s + 75 - f, "awake": 1, "thinking_share": 0.15}
        for s in t.SEEDS for f in t.FEES
    ]
    stats = t.summarize(rows)
    assert stats[45]["late_delta"] == [30, 30, 30]
    assert stats[30]["all_higher"] == 16
