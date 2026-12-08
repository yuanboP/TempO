import unittest

from moorage.index import (
    BerthUnknown,
    build_index,
    duplicate_codes,
    expand_services,
    normalise_code,
    resolve_berth,
    usable_length,
)
from moorage.records import Berth

from fixtures import WALL


class NormaliseTests(unittest.TestCase):
    def test_punctuation_and_case_are_folded(self):
        self.assertEqual(normalise_code("a-01"), "A01")
        self.assertEqual(normalise_code(" B 02 "), "B02")
        self.assertEqual(normalise_code("A01"), "A01")

    def test_service_aliases_expand_both_ways(self):
        self.assertIn("shorepower", expand_services(("cold_ironing",)))
        self.assertIn("coldironing", expand_services(("shore_power",)))
        self.assertIn("crane", expand_services(("gantry",)))

    def test_unknown_service_survives_expansion(self):
        self.assertEqual(expand_services(("tugs",)), frozenset({"tugs"}))


class IndexTests(unittest.TestCase):
    def test_every_berth_is_indexed_under_its_folded_code(self):
        index = build_index(WALL)
        self.assertEqual(set(index), {"A01", "A02", "A03", "B01", "B02"})

    def test_ordinals_follow_wall_order(self):
        index = build_index(WALL)
        self.assertEqual(index["A01"].ordinal, 0)
        self.assertEqual(index["B02"].ordinal, 4)

    def test_fendering_is_deducted(self):
        self.assertEqual(usable_length(WALL[0]), 97.0)
        self.assertEqual(usable_length(WALL[3]), 195.5)

    def test_resolve_accepts_loose_spelling(self):
        self.assertEqual(resolve_berth(WALL, "b 01").berth.code, "B-01")

    def test_resolve_rejects_unknown_code(self):
        with self.assertRaises(BerthUnknown):
            resolve_berth(WALL, "Z-99")

    def test_duplicate_codes_are_reported(self):
        doubled = list(WALL) + [Berth("a01", 50.0, 5.0)]
        self.assertEqual(duplicate_codes(doubled), ("A01",))


if __name__ == "__main__":
    unittest.main()
