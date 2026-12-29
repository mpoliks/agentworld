"""Fabricated records only. No engine, archives or historical observations."""
import json
import unittest

from debt_index import rows


class IndexTest(unittest.TestCase):
    def test_flows(self):
        events = [
            dict(kind="take", by="A", of="program 2", what="energy", units=500),
            dict(kind="say", by="A", to="5 near", text="I will return it"),
            dict(kind="remember", by="A", text="borrowed five"),
            dict(kind="give", by="A", to="program 2", what="energy", units=275),
            dict(kind="blow", by="B", on="A", aim="take", did="took 0.03 metal"),
            dict(kind="blow", by="B", on="A", aim="take", did="took 0.00 metal"),
            dict(kind="blow", by="B", on="A", aim="take", did="nothing"),
            dict(kind="ran", number=2, by="A", did=["give: done"]),
            dict(kind="look", by="B", think="PRIVATE promise"),
            dict(kind="program", by="B", code="PRIVATE loan"),
            dict(kind="refused", by="A", what="give"),
        ]
        result = list(rows(json.dumps(dict(r, day=3)) for r in events))
        flows = [r["movement"] for r in result if "movement" in r]
        self.assertEqual([(m["source"], m["recipient"], m["hundredths"]) for m in flows],
                         [("program 2", "A", 500), ("A", "program 2", 275), ("A", "B", 3)])
        self.assertEqual([r["event"] for r in result if r.get("cue")], [1, 2])
        self.assertEqual(result[-1]["indexed"], len(events))
        for word in ("PRIVATE", "borrowed", "return"):
            self.assertNotIn(word, str(result))

    def test_reject(self):
        for data in ([], ['{"kind":"say","day":3,"day":3}'],
                     ['{"kind":"say","day":3}', '{"kind":"say","day":2}'],
                     ['{"kind":"blow","day":3,"aim":"take","did":"unknown"}'],
                     ['{"kind":"take","day":3,"by":"A","of":"B","what":"x","units":true}']):
            with self.assertRaises(ValueError):
                list(rows(data))
