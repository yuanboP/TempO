import unittest

from sortation import Chute, Parcel, SortPlan
from sortation.audit import narrowest_mask, shadowed_chutes, unreachable_chutes


def sample_plan():
    return SortPlan([
        Chute("C1", "NL/AMS/*", capacity=2),
        Chute("C2", "NL/**"),
        Chute("C3", "DE/{BER,MUC}"),
        Chute("C9", "**"),
    ])


class PlanTest(unittest.TestCase):
    def test_route_prefers_declaration_order(self):
        plan = sample_plan()
        self.assertEqual(plan.route(Parcel("p1", "NL/AMS/ZUID")).code, "C1")
        self.assertEqual(plan.route(Parcel("p2", "NL/RTM/HAVEN")).code, "C2")
        self.assertEqual(plan.route(Parcel("p3", "DE/MUC")).code, "C3")
        self.assertEqual(plan.route(Parcel("p4", "PT/LIS")).code, "C9")

    def test_route_without_catch_all(self):
        plan = SortPlan([Chute("C1", "NL/AMS/*")])
        self.assertIsNone(plan.route(Parcel("p1", "BE/BRU")))

    def test_chute_lookup(self):
        plan = sample_plan()
        self.assertEqual(plan.chute("C3").mask, "DE/{BER,MUC}")
        self.assertIsNone(plan.chute("nope"))

    def test_duplicate_codes_rejected(self):
        with self.assertRaises(ValueError):
            SortPlan([Chute("C1", "NL/**"), Chute("C1", "DE/**")])

    def test_load_table(self):
        plan = sample_plan()
        parcels = [
            Parcel("a", "NL/AMS/ZUID"),
            Parcel("b", "NL/AMS/NOORD"),
            Parcel("c", "NL/RTM/HAVEN"),
            Parcel("d", "DE/BER"),
        ]
        counts, spilled = plan.load_table(parcels)
        self.assertEqual(counts, {"C1": 2, "C2": 1, "C3": 1, "C9": 0})
        self.assertEqual(spilled, 0)

    def test_load_table_spill(self):
        plan = SortPlan([Chute("C1", "NL/**")])
        counts, spilled = plan.load_table([Parcel("a", "DE/BER")])
        self.assertEqual(counts, {"C1": 0})
        self.assertEqual(spilled, 1)

    def test_over_capacity(self):
        plan = sample_plan()
        parcels = [Parcel(str(i), "NL/AMS/ZUID") for i in range(3)]
        self.assertEqual(plan.over_capacity(parcels), ["C1"])

    def test_add_chute(self):
        plan = SortPlan([Chute("C1", "NL/**")])
        plan.add_chute("C2", "DE/**", 5)
        self.assertEqual(plan.route(Parcel("a", "DE/BER")).code, "C2")
        with self.assertRaises(ValueError):
            plan.add_chute("C2", "FR/**")


class AuditTest(unittest.TestCase):
    def test_unreachable(self):
        plan = sample_plan()
        self.assertEqual(
            unreachable_chutes(plan, ["NL/AMS/ZUID", "DE/BER"]), ["C2", "C9"]
        )

    def test_shadowed(self):
        plan = sample_plan()
        self.assertEqual(shadowed_chutes(plan, ["NL/AMS/ZUID"]), ["C2", "C9"])

    def test_narrowest(self):
        self.assertEqual(narrowest_mask(sample_plan()), "NL/AMS/*")


if __name__ == "__main__":
    unittest.main()
