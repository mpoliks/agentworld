import csv
import json
from pathlib import Path

from scripts.astra.machines import grants, physics, trial

OUT = Path("docs/research/h6_machines")


def test_survival():
    s = json.loads((OUT / "grants.json").read_text())
    for k in ("solo", "pooled", "shared"):
        assert len(s[k + " minus none"]["maps"]) == 24
        if k != "solo":
            for delta, a, b in zip(
                s[k + " minus solo"]["maps"],
                s[k + " minus none"]["maps"],
                s["solo minus none"]["maps"],
                strict=True,
            ):
                assert abs(delta - a + b) < 1e-10
        assert s[k + "_peer"]["energy"] == 0
    assert s["solo minus solo_peer"]["positive"] == 24


def test_complements():
    from unittest.mock import patch

    def fake(seed, arm, side=0):
        return [[i, side, 0] for i in range(24)]

    with patch.object(grants, "game", fake):
        row = grants.one(0)
    for i, (a, b) in enumerate(zip(row["solo"], row["solo_peer"], strict=True)):
        assert a[0] == b[0] == i
        assert {a[1], b[1]} == {0, 1}


def test_carry_timing():
    assert physics.race(914011) == ["carried off", "gather"]
    assert physics.race(914010) == ["gather", "carried off"]
    assert 914011 in physics.targeted()


def test_archive(tmp_path):
    log = trial.read()
    a = trial.audit(log)
    assert len(a["machines"][3]["body"]) == 8
    assert a["machines"][3]["energy_out"] == {}
    assert a["final_energy"][3] == 7775
    assert a["machines"][1]["energy_out"]["Nero"] == a["machines"][1]["energy_in"]["Nero"]
    assert json.loads(json.dumps(a)) == json.loads((OUT / "trial.json").read_text())
    with (OUT / "codes.csv").open() as f:
        for i, (row, e) in enumerate(zip(csv.DictReader(f), log, strict=True)):
            assert row["kind"] == e["kind"] and int(row["index"]) == i
            assert row["labels"] == ("|".join(trial.codes(i, e)) or "-")
    p = tmp_path / "packet.jsonl"
    trial.packet(log, p)
    assert all("code" not in json.loads(x) for x in p.read_text().splitlines())
