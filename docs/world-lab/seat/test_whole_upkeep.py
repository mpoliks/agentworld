import unittest
from whole_upkeep import charge, local_effect, sleeping_bound


class Upkeep(unittest.TestCase):
    def test_rounding(self):
        for bonus in range(301):
            for base in range(10, 121, 10):
                self.assertEqual(charge(base, bonus), max(1, round(base*100/(100+bonus))))

    def test_balance(self):
        for balance, woke, change in [(99,False,0), (100,True,-100),
                                      (109,True,-100), (110,False,10)]:
            result = local_effect(balance, 400)
            self.assertEqual((result["newly_awake"],result["energy_difference"]), (woke,change))
        self.assertEqual(local_effect(110,401)["pages"], 2)
        self.assertEqual(local_effect(100,0)["fee"], 0)

    def test_sleeping(self):
        for energy, bounds in [(24,(0,0)),(25,(0,1)),(99,(0,1)),(100,(1,1)),(219,(1,1))]:
            self.assertEqual(sleeping_bound(energy), bounds)
        for bad in (-1, 220, True):
            with self.assertRaises(ValueError):
                sleeping_bound(bad)
