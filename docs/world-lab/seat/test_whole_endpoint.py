import unittest
from whole_endpoint import cohort, score


def morning(day, ids):
    return dict(day=day, kind="day", programs={str(i): [[], {}, 1, 0, None] for i in ids})


def work(day, i, act="gather: done"):
    return dict(day=day, kind="ran", number=i, did=[act])


class Endpoint(unittest.TestCase):
    def test_select(self):
        rows = [dict(kind="build", day=day, by=who, number=i, units=n)
                for day, who, i, n in [(1,"a",1,5),(2,"a",2,3),(3,"a",3,1),
                                      (4,"b",1,1),(5,"b",2,0),(6,"program 9",3,1)]]
        rows += [work(36,i) for i in (1,2,3)] + [morning(41,[1,2,3])]
        self.assertEqual(cohort(rows, {"a","b"}), {1})
        rows[6] = work(35,1)
        self.assertFalse(cohort(rows, {"a","b"}))

    def test_score(self):
        rows = [work(55,1),work(56,2),work(57,3,"not done: gather: empty"),
                work(58,4),work(59,5,"give: done"),work(60,2),morning(61,[1,2,3,5])]
        self.assertEqual(score({1,2,3,4,5},rows), (1,5,0.2))
        self.assertEqual(score(set(),rows), (0,0,None))
        for bad in [rows[:-1], rows+[rows[-1]]]:
            with self.assertRaises(ValueError):
                score({1},bad)


class Matched(unittest.TestCase):
    def test_histories(self):
        from whole_endpoint import matched
        history = [morning(i, []) for i in range(2, 42)]
        continued = history + [dict(kind="look", day=41, read=False, lost=None),
                               dict(kind="asleep", day=42)] + [morning(i, []) for i in range(42, 62)]
        arms = dict.fromkeys(("as-it-was", "new-minds", "no-notes", "both"), continued)
        self.assertEqual(matched(history, arms, set())["both"], (0, 0, None))
        for bad in [continued[:-1], continued[:42]+continued[43:],
                    [morning(2, [1])]+continued[1:],
                    continued[:40]+[dict(kind="look", day=41, lost="timeout")]+continued[41:],
                    continued+[dict(kind="ran", day=61)]]:
            with self.assertRaises(ValueError):
                matched(history, dict(arms, both=bad), set())
        del arms["both"]
        with self.assertRaises(ValueError):
            matched(history, arms, set())
