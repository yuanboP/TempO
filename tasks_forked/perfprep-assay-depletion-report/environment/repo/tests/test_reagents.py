import unittest

from benchtop.reagents import (
    consumed_uL,
    depletion_state,
    nominal_charge,
    reagent_groups,
)

from tests.fixtures import demo_plate


class ReagentTest(unittest.TestCase):
    def setUp(self):
        self.plate = demo_plate()

    def test_consumed(self):
        self.assertEqual(consumed_uL(0), 0.0)
        self.assertEqual(consumed_uL(40000), 100.0)

    def test_states(self):
        self.assertEqual(depletion_state(180.0, 200.0), "ok")
        self.assertEqual(depletion_state(39.0, 200.0), "low")
        self.assertEqual(depletion_state(0.0, 200.0), "empty")
        self.assertEqual(depletion_state(-2.0, 200.0), "empty")

    def test_groups_cover_plate(self):
        groups = reagent_groups(self.plate)
        total = sum(len(ids) for ids in groups.values())
        self.assertEqual(total, len(self.plate))
        self.assertEqual(sorted(groups), ["buffer", "lysate", "tracer"])

    def test_nominal_charge(self):
        charge = sum(nominal_charge(self.plate, r) for r in reagent_groups(self.plate))
        self.assertEqual(round(charge, 4),
                         round(sum(w.nominal_uL for w in self.plate.wells), 4))


if __name__ == "__main__":
    unittest.main()
