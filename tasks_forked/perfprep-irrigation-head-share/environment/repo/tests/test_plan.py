import unittest

import fixtures

from sluice import plan


class PlanTest(unittest.TestCase):
    def test_rows_are_sorted_head_outwards(self):
        turn = plan.build_plan(fixtures.small(), fixtures.orders())
        self.assertEqual(
            [row.channel for row in turn.rows],
            ["MAIN-A", "MAIN-B", "LAT-A1", "LAT-B1"],
        )
        self.assertEqual(turn.district, "Poplar Ditch")

    def test_overdrawn_channels(self):
        self.assertEqual(
            plan.overdrawn(fixtures.small(), fixtures.orders()), ["LAT-B1"]
        )

    def test_turn_volume_clamps_each_order(self):
        self.assertEqual(
            plan.turn_volume(fixtures.small(), fixtures.orders()),
            120 + 400 + 200 + 700,
        )


if __name__ == "__main__":
    unittest.main()
