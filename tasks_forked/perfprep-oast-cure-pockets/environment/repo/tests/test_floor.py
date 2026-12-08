import unittest

from oasting.floor import finish_floor, rake_out, settle_draught, turn_layer
from oasting.kiln import bound_floors, kiln_for, unbind
from oasting.types import Pocket


def _pockets():
    return [
        Pocket("A", "Goldings", 20.0, 0.80),
        Pocket("B", "Goldings", 19.5, 0.81),
        Pocket("C", "Challenger", 22.0, 0.78),
    ]


class FloorTests(unittest.TestCase):
    def setUp(self):
        for floor_id in list(bound_floors()):
            unbind(floor_id)

    def test_settle_draught_uses_bound_kiln(self):
        facing = settle_draught("east-1", wind_from="west")
        self.assertEqual(facing, "lee")
        self.assertIs(kiln_for("east-1"), kiln_for("east-1"))

    def test_turn_layer_preserves_order(self):
        readings = turn_layer(_pockets(), "east-1")
        self.assertEqual([r.label for r in readings], ["A", "B", "C"])

    def test_finish_floor_banks(self):
        readings = finish_floor(_pockets(), "east-2")
        self.assertEqual(len(readings), 3)
        kiln = kiln_for("east-2")
        self.assertTrue(kiln.banked)
        self.assertEqual(rake_out("east-2")["banked"], True)

    def test_finish_then_rake_share_the_floor(self):
        finish_floor(_pockets(), "east-3")
        info = rake_out("east-3")
        self.assertEqual(info["floor_id"], "east-3")
        self.assertGreaterEqual(info["draws"], 3)


if __name__ == "__main__":
    unittest.main()
