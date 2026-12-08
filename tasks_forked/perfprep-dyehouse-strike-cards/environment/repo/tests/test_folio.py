from __future__ import annotations

import unittest

from tests.support import lot  # noqa: F401 — puts repo root on path

from dyehouse.archive import UnknownHouse, pull_folio
from dyehouse.folio import UnknownShade


class FolioTests(unittest.TestCase):
    def test_mersey_lists_known_shades(self) -> None:
        folio = pull_folio("mersey-mill")
        self.assertEqual(folio.house_id, "mersey-mill")
        self.assertEqual(folio.season, "2024-a")
        self.assertIn("navy-22", folio)
        self.assertEqual(len(folio), 5)
        self.assertEqual(
            folio.known_shades(),
            ["chrome-khaki", "direct-sky", "navy-22", "sulphur-black", "vat-indigo"],
        )

    def test_recipe_fields(self) -> None:
        rec = pull_folio("mersey-mill").recipe("navy-22")
        self.assertEqual(rec.klass, "reactive")
        self.assertEqual(rec.dyestuff, "reactive-navy-k")
        self.assertEqual(rec.liquor_ratio, 8.0)
        self.assertEqual(rec.hold_minutes, 45)
        self.assertEqual(rec.temp_c, 60)

    def test_houses_disagree_on_same_shade_code(self) -> None:
        mersey = pull_folio("mersey-mill").recipe("navy-22")
        calder = pull_folio("calder-works").recipe("navy-22")
        self.assertEqual(mersey.klass, calder.klass)
        self.assertNotEqual(mersey.dyestuff, calder.dyestuff)
        self.assertNotEqual(mersey.liquor_ratio, calder.liquor_ratio)

    def test_unknown_shade(self) -> None:
        folio = pull_folio("mersey-mill")
        with self.assertRaises(UnknownShade) as ctx:
            folio.recipe("no-such-shade")
        self.assertEqual(ctx.exception.shade, "no-such-shade")
        self.assertEqual(ctx.exception.house_id, "mersey-mill")

    def test_unknown_house(self) -> None:
        with self.assertRaises(UnknownHouse) as ctx:
            pull_folio("no-such-house")
        self.assertEqual(ctx.exception.house_id, "no-such-house")


if __name__ == "__main__":
    unittest.main()
