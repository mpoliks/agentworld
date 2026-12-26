import copy

import pytest

from scripts.astra.switch_replay import Replay, checkpoint, digest, schedule
from scripts.swarm.transition import live, pair, seats


def test_timing_and_feedback(tmp_path):
    a = Replay(tmp_path, "A", 981301, "fixture")
    b = Replay(tmp_path, "B", 981301, "fixture")
    assert a.look("Cleo", 0)["seed"] != b.look("Cleo", 0)["seed"]
    assert schedule("A", 35) == "today"
    assert schedule("A", 36) == schedule("B", 1) == "words free"
    with pytest.raises(ValueError):
        schedule("B", 81)
    for i in [35, 36]:
        w = copy.deepcopy(a.w)
        w.costs = pair.COSTS[schedule("A", i)]
        before = w.seats["Cleo"].hours
        note = seats.did(w, "Cleo", {"do": "say", "to": "Cato", "text": "hello"})
        assert ("no time" in note) == (i == 36)
        assert before - w.seats["Cleo"].hours == pytest.approx(w.costs.say * w.costs.words)


def test_missing(tmp_path):
    x = Replay(tmp_path, "A", 981301, "fixture")
    with pytest.raises(live.Paused):
        x.day()
    assert not x.complete() and not list(x.folder.glob("day*"))
    with pytest.raises(live.Paused):
        x.day()


def test_replay(tmp_path):
    class Empty(Replay):
        def read(self, x):
            key = digest(x)
            checkpoint(
                self.folder / (key + ".reply"),
                {
                    "request": key,
                    "reply": {"content": '{"acts":[]}', "tokens": 12, "prompt_tokens": 2500},
                },
            )
            return super().read(x)

    for cls in (Empty, Replay):
        x = cls(tmp_path, "A", 981301, "fixture")
        for _ in range(5):
            x.day()
        assert len(x.events) == 120 and not x.complete()
    with pytest.raises(ValueError):
        checkpoint(x.folder / "day-01.json", {})


def test_unread_stops_before_day_six(tmp_path):
    class Bad(Replay):
        def read(self, x):
            return {"content": "unreadable", "tokens": 12, "prompt_tokens": 2500}

    x = Bad(tmp_path, "B", 981301, "fixture")
    for _ in range(5):
        x.day()
    assert x.halt and not x.complete()
    with pytest.raises(live.Paused):
        x.day()


def test_clock_only(tmp_path, monkeypatch):
    # Isolate scheduling from economic feasibility. No live choices here.
    prices = []
    checks = []

    def tick(self):
        prices.append(self.w.costs)
        self.w.days.append({"day": self.w.day})
        self.w.day += 1

    def watch(self):
        checks.append(self.w.day - self.since)
        return []

    monkeypatch.setattr(live.Live, "day", tick)
    monkeypatch.setattr(live.Live, "trouble", watch)
    x = Replay(tmp_path, "A", 981301, "fixture")
    for _ in range(80):
        assert not x.complete()
        x.day()
    assert checks == [5, 10]
    assert prices == [pair.COSTS["today"]] * 35 + [pair.COSTS["words free"]] * 45
    assert x.complete()
