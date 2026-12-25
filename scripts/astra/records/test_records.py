from .review import search
from .swaps import match


def test_greedy():
    x = [
        (i, {"by": a, "to": b, "day": d, "what": k, "units": n})
        for i, (a, b, d, k, n) in enumerate(
            [
                ("A", "B", 1, "salt", 2),
                ("B", "A", 2, "salt", 3),
                ("B", "A", 4, "salt", 2),
                ("B", "A", 4, "clay", 2),
            ]
        )
    ]
    assert match(x, 2, "different") == []
    assert match(x, 3, "different") == [(0, 3)]
    assert match(x, 3, "same") == [(0, 1)]
    assert match(x, 3, "exact") == [(0, 2)]
    assert match(x, 3, "any") == [(0, 1)]


def test_text():
    assert [
        a
        for a, _, _ in search(
            [
                {"kind": "say", "text": "borrow"},
                {"kind": "program", "code": "credit"},
                {"kind": "look", "think": "loan"},
            ]
        )
    ] == ["narrow", "extended"]
