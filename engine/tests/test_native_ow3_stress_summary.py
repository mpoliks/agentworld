"""Small synthetic fixtures for stress reporting. No engine execution."""
import json

import pytest

from scripts.swarm.native.open_world_stress_summary import summarize


def test_complete_only_and_map_weighting(tmp_path):
    with pytest.raises(FileNotFoundError):
        summarize(tmp_path)
    for n in (50, 150):
        for seed in range(5401, 5417):
            blocked = int(seed == 5401)
            row = {
                "n": n, "seed": seed, "days": 60, "seconds": 1,
                "curve": [[1 + blocked, blocked, blocked, 0, 0]] * 14,
                "events": {"regional_bloom": 1, "regional_desiccation": 1},
                "counts": dict.fromkeys(("wire give", "wire take", "retired after retrieval",
                                         "recursive", "post", "use", "sign", "make"), 1),
            }
            path = tmp_path / f"{seed}-{n}.json"
            path.write_text(json.dumps(row))
    rows, table = summarize(tmp_path)
    assert len(rows) == 32 and "seconds" not in rows[0]
    assert table.count("Reach 1 · 6.2% ± 6.2%") == 2
    path.write_text(json.dumps({**row, "days": 59}))
    with pytest.raises(AssertionError):
        summarize(tmp_path)
