import unittest

from lockside.hail import waiting_in_hail_order
from lockside.waterway import seed_flight


class HailTests(unittest.TestCase):
    def test_order_skips_locked_in_and_sorts(self):
        _office, cottage, chambers, _pounds = seed_flight(n_chambers=1)
        waiting = waiting_in_hail_order(chambers[0], cottage)
        self.assertEqual(
            [c.id for c in waiting],
            ["K0-w", "K0-d", "K0-a", "K0-b", "K0-c"],
        )

    def test_pencil_arrival_is_visible(self):
        from lockside.models import Craft

        _office, cottage, chambers, _pounds = seed_flight(n_chambers=1)
        cottage.pencil_arrival(
            Craft("K0-z", "Zinnia", 2.0, 1.0, "P0U", hailed_at=0)
        )
        waiting = waiting_in_hail_order(chambers[0], cottage)
        self.assertEqual(waiting[0].id, "K0-z")


if __name__ == "__main__":
    unittest.main()
