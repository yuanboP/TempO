"""Behaviour of report rendering."""

import unittest
from decimal import Decimal

from ledgerkit.render import money, pad, render_close


class RenderTest(unittest.TestCase):
    def test_money_two_decimals(self):
        self.assertEqual(money(Decimal("1234.5")), "1,234.50")
        self.assertEqual(money(Decimal("-3")), "-3.00")

    def test_pad_right_aligns(self):
        self.assertEqual(pad("cash", "1.00", width=12), "cash    1.00")

    def test_render_close_lines(self):
        report = {
            "period": "2026-01",
            "movement": {"assets:cash": (Decimal("10.00"), Decimal("4.00"))},
            "activity": {"assets": Decimal("6.00")},
            "unbalanced": ["2026-01-09"],
        }
        lines = render_close(report)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[1].startswith("assets:cash"))
        self.assertTrue(lines[1].endswith("6.00"))
        self.assertTrue(lines[3].endswith("2026-01-09"))


if __name__ == "__main__":
    unittest.main()
