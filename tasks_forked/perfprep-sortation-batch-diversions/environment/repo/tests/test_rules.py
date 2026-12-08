import unittest

from sortation import Diversion, Parcel, from_scan
from sortation.manifest import dump_plan, load_plan
from sortation.rules import explain_diversions, targets

DOCUMENT = {
    "chutes": [
        {"code": "C1", "mask": "NL/AMS/*", "capacity": 40},
        {"code": "C2", "mask": "NL/**", "capacity": 0},
        {"code": "C9", "mask": "**", "capacity": 0},
    ],
    "diversions": [
        {"when": "NL/AMS/ZUID", "to_chute": "C9", "reason": "belt down"},
        {"when": "NL/**", "to_chute": "C2", "reason": "depot request"},
    ],
}


class RulesTest(unittest.TestCase):
    def test_explain(self):
        plan = load_plan(DOCUMENT)
        self.assertEqual(
            explain_diversions(plan.diversions, "NL/AMS/ZUID"),
            [
                "NL/AMS/ZUID -> C9 (belt down)",
                "NL/** -> C2 (depot request)",
            ],
        )
        self.assertEqual(explain_diversions(plan.diversions, "DE/BER"), [])

    def test_targets(self):
        rules = [Diversion("NL/**", "C2", "x"), Diversion("DE/**", "C2", "y")]
        self.assertEqual(targets(rules), ["C2"])

    def test_repr(self):
        self.assertIn("NL/**", repr(Diversion("NL/**", "C2", "x")))


class ManifestTest(unittest.TestCase):
    def test_round_trip(self):
        plan = load_plan(DOCUMENT)
        self.assertEqual(len(plan.chutes), 3)
        self.assertEqual(len(plan.diversions), 2)
        self.assertEqual(dump_plan(plan), DOCUMENT)

    def test_from_scan(self):
        parcel = from_scan({"id": 7, "destination": "NL/AMS/ZUID", "weight_g": "900"})
        self.assertEqual(parcel, Parcel("7", "NL/AMS/ZUID", 900))


if __name__ == "__main__":
    unittest.main()
