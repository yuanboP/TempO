import unittest

from inletvac.circuit import GRATE_FACTOR, VacuumCircuit, spin_pto
from inletvac.roster import Catalog


class TestSpinPto(unittest.TestCase):
    def test_state_keys(self):
        state = spin_pto(2500)
        self.assertTrue(state["boom_wet"])
        self.assertEqual(state["tank_litres"], 2500.0)
        self.assertGreater(state["vacuum_kpa"], 0)

    def test_larger_tank_pulls_harder_until_cap(self):
        small = spin_pto(500)
        big = spin_pto(2500)
        capped = spin_pto(10_000)
        self.assertLess(small["vacuum_kpa"], big["vacuum_kpa"])
        self.assertEqual(capped["vacuum_kpa"], 80.0)


class TestVacuumCircuit(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog.sample()
        self.circuit = VacuumCircuit(tank_litres=2500, serial="C-9")

    def test_draw_matches_formula(self):
        inlet = self.catalog.get("N-001")
        rec = self.circuit.draw(inlet)
        expected = round(
            inlet.last_debris_kg
            * GRATE_FACTOR[inlet.grate_type]
            * (inlet.depth_cm / 120.0),
            3,
        )
        self.assertEqual(rec.asset_id, inlet.asset_id)
        self.assertEqual(rec.debris_kg, expected)
        self.assertEqual(rec.vacuum_kpa, self.circuit.state["vacuum_kpa"])
        self.assertEqual(rec.operator, "")
        self.assertEqual(rec.pass_no, 1)

    def test_unknown_grate_raises(self):
        inlet = self.catalog.get("N-001")
        bad = inlet._replace(grate_type="slot")
        with self.assertRaises(ValueError):
            self.circuit.draw(bad)

    def test_repeat_draw_same_vacuum(self):
        inlet = self.catalog.get("S-009")
        a = self.circuit.draw(inlet)
        b = self.circuit.draw(inlet)
        self.assertEqual(a.vacuum_kpa, b.vacuum_kpa)
        self.assertEqual(a.debris_kg, b.debris_kg)


if __name__ == "__main__":
    unittest.main()
