import json
import re

import pytest

from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import screen

GOOD = [{"turns": 64, "rejected": 0, "made": 8, "invalid": 0}] * 3


@pytest.fixture
def cells(monkeypatch):
    for name in ("plan", "TURNS", "snapshots", "folder", "SOURCES"):
        monkeypatch.setattr(iv, name, getattr(iv, name))
    screen.use()
    return iv.plan(iv.snapshots("olmo3")[0])[1]


def replies(cells, wrong=()):
    return [(c, {"raw": json.dumps({"answer": c["right"] + (c["question"] in wrong)})}) for c in cells]


def test_same_questions_for_every_model(cells):
    assert len(cells) == 32 * 10 + 48 == len({c["id"] for c in cells})
    assert cells == iv.plan(iv.snapshots("gemma4")[0])[1]
    assert iv.folder("olmo3").name == "screen-olmo3"
    assert screen.SOURCE in iv.SOURCES and screen.INTERVIEW3 in iv.SOURCES


def test_sums_are_right():
    for kind, text, right in screen.sums():
        n = [int(x) for x in re.findall(r"\d+", text)]
        if kind == "gain":
            want = n[0] * (n[2] - n[1])
        elif kind == "change":
            want = n[0] - n[1] + n[2]
        elif kind == "average":
            want = n[0] * n[1] / 100
        else:
            want = max(n[0], n[1] - n[2])
        assert right == want and 0 <= right <= 99, text


def test_verdict_uses_only_the_marked_questions(cells):
    units = [c["question"] for c in cells if c["part"] == "screen"]
    assert screen.verdict(screen.answers(replies(cells, {"units", *units})), GOOD) == []
    assert screen.verdict(screen.answers(replies(cells, {"tool"})), GOOD) == ["rules: tool 0%"]
    assert screen.verdict(screen.answers(replies(cells, {"gain"})), GOOD) == ["arithmetic 75%"]
    assert not screen.answers([(c, {"raw": None}) for c in cells])["rules"]["idle"]


def test_verdict_reads_the_games(cells):
    said = screen.answers(replies(cells))
    bad = [{"turns": 64, "rejected": 17, "made": 7, "invalid": 2}] * 3
    assert len(screen.verdict(said, bad)) == 3
