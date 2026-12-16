"""CPU checks for the optional Metal benchmark."""

import json

import pytest

from scripts.astra import metal


@pytest.mark.parametrize(
    ("pressure", "swap", "elapsed"), [(2, 0, 0), (4, 0, 0), (1, 257, 0), (1, 0, 301)]
)
def test_stop(pressure, swap, elapsed):
    with pytest.raises(RuntimeError):
        metal.guard({"pressure": pressure, "swap_mib": swap}, 0, elapsed)


def test_preflight(monkeypatch, tmp_path):
    monkeypatch.setattr(metal, "memory", lambda: {"pressure": 2, "swap_mib": 25})
    with pytest.raises(RuntimeError, match="pressure"):
        metal.probe(1, tmp_path, [], 25, {})
    assert not list(tmp_path.iterdir())


def test_rates():
    row = {
        "prompt_n": 100,
        "prompt_ms": 200,
        "predicted_n": 20,
        "predicted_ms": 1000,
        "valid": True,
    }
    result = metal.rates([row] * 8, 20)
    assert result["valid"] == 8
    assert result["prompt_tps_per_stream"] == 500
    assert result["predicted_tps_per_stream"] == 20
    assert result["generated_per_wall_s"] == 8
    assert result["stage3_seed_h"] == 1
    assert result["stage3_seeds_8h"] == 8
    assert result["stage2_seeds_8h"] == 4


def test_fixture(monkeypatch):
    payloads = metal.payloads()
    assert len({p["seed"] for p in payloads}) == 8
    response = {"actions": [{"op": "idle"}], "memo": ""}

    def fake(*args):
        return {
            "choices": [{"message": {"content": json.dumps(response)}}],
            "timings": dict.fromkeys(("prompt_n", "prompt_ms", "predicted_n", "predicted_ms"), 1),
        }

    monkeypatch.setattr(metal.LocalConnection, "query", fake)
    assert metal.ask("unused", payloads[0])["valid"]
    response["actions"][0]["op"] = "unknown"
    assert not metal.ask("unused", payloads[0])["valid"]
