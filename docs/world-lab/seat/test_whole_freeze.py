"""Invented records only."""
import unittest
from whole_freeze import audit, founders


def fixture():
    people = founders(1201)
    live = people.copy()
    rows = []
    for day in range(1, 41):
        rows.extend(dict(day=day, kind="look", look=1, by=n) for n in live)
        if day == 1:
            rows.append(dict(day=1, kind="program", number=1))
            rows.append(dict(day=1, kind="born", by=live[0], name="Rand"))
            live.append("Rand")
        if day == 2:
            rows.extend(dict(day=2, kind="build", number=1, by=n, units=u)
                        for n, u in [(live[0], 10), (live[1], 0), ("program 1", 10), ("Rand", 4)])
            rows.append(dict(day=2, kind="merged", name=live.pop()))
        if day in (35, 36):
            rows.append(dict(day=day, kind="ran", number=1, did=["gather: zero"]))
        rows.append(dict(day=day+1, kind="day", people={n: [[], 1, 1, 0] for n in live},
                         programs={"1": [[], {}, 1, 0, None]}))
    return rows, people


class Freeze(unittest.TestCase):
    def test_removed_builder(self):
        rows, people = fixture()
        self.assertEqual(people[:2], ["Yaro", "Xani"])
        result = audit(rows, people)
        self.assertEqual(result["eligible_ids"], [1])
        self.assertEqual(result["evidence"][0]["active_nights"], [36])
        self.assertEqual(result["evidence"][0]["being_builders"], 2)

    def test_program_and_zero(self):
        rows, people = fixture()
        next(r for r in rows if r["kind"] == "build" and r["by"] == "Rand")["units"] = 0
        self.assertEqual(audit(rows, people)["status"], "undefined-empty")

    def test_refusal_and_early_work(self):
        rows, people = fixture()
        next(r for r in rows if r["kind"] == "ran" and r["day"] == 36)["did"] = ["not done: move: no"]
        self.assertEqual(audit(rows, people)["denominator"], 0)

    def test_incomplete(self):
        rows, people = fixture()
        for bad in (rows[:-1], rows[1:], rows + [rows[-1]]):
            with self.assertRaises(ValueError):
                audit(bad, people)
