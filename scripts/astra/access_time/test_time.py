from .analyse import estimate, rows
from .run import ARMS, H


def test_count_early_deaths():
    data = {
        a: {
            str(h): {"days": min(h, d), "alive": int(h < d), "living": int(h < d), "receipts": 10}
            for h in H
        }
        for a, d in zip(ARMS, (120, 241), strict=True)
    }
    assert [r["late"] for r in rows(data)] == [0, 0, 0, 0, 120, 121]
    stats = estimate([0] * 96, [121] * 48 + [-121] * 48)
    assert stats["wins"] == stats["losses"] == 48
    assert stats["delta"] == 0 and stats["low"] < 0 < stats["high"]
