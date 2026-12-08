import unittest

from blockloft.hoist import HoistRefused, hoist_fall
from blockloft.purchase import Purchase


class HoistTests(unittest.TestCase):
    def test_hoist_ok(self):
        p = Purchase("W1", "watch $block:block $cheek:sheave on $fall:rope")
        ticket = hoist_fall(p, "watch fiddle ash on sisal")
        self.assertEqual(ticket.tag, "W1")
        self.assertEqual(ticket.binds["block"], "fiddle")
        self.assertEqual(ticket.binds["fall"], "sisal")

    def test_hoist_refused(self):
        p = Purchase("W1", "watch $block:block $cheek:sheave on $fall:rope")
        with self.assertRaises(HoistRefused):
            hoist_fall(p, "luff 3 lignum on manila")


if __name__ == "__main__":
    unittest.main()
