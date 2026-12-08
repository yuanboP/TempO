from __future__ import annotations

import unittest

from tests.support import lot

from dyehouse.types import Recipe
from dyehouse.vats import liquor_for, pack_vats


def rec(shade: str, klass: str, ratio: float) -> Recipe:
    return Recipe(
        shade=shade,
        klass=klass,
        dyestuff="d",
        mordant="none",
        liquor_ratio=ratio,
        hold_minutes=10,
        temp_c=40,
    )


class VatTests(unittest.TestCase):
    def test_liquor_for(self) -> None:
        self.assertEqual(liquor_for(lot("A", "x", 5.0), rec("x", "direct", 20.0)), 100.0)

    def test_single_lot_too_large(self) -> None:
        with self.assertRaises(ValueError):
            pack_vats(
                [lot("A", "x", 10.0)],
                [rec("x", "direct", 30.0)],
                vat_capacity_l=200.0,
            )

    def test_empty(self) -> None:
        self.assertEqual(pack_vats([], [], vat_capacity_l=100.0), [])


if __name__ == "__main__":
    unittest.main()
