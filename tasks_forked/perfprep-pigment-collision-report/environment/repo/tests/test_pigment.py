"""Bench tests."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pigment import (
    BAND_COUNT,
    Swatch,
    group_by_shade,
    make_swatch,
    matches,
    repeated_codes,
    shade_count,
    sheen_gap,
    signature_table,
    spectral_signature,
    unique_swatches,
)
from pigment.intake import batch_shades, confirm_replacement, partition_batch

BASE = (12.0, 30.0, 44.0, 18.0, 9.0, 51.0, 27.0, 33.0, 6.0, 40.0, 22.0, 15.0)
OTHER = (60.0, 4.0, 11.0, 47.0, 38.0, 2.0, 19.0, 9.0, 55.0, 13.0, 31.0, 26.0)


def scaled(bands, factor):
    return tuple(reading * factor for reading in bands)


class SwatchTests(unittest.TestCase):
    def test_band_count_is_checked(self):
        with self.assertRaises(ValueError):
            Swatch(code="X", name="short", bands=(1.0, 2.0))

    def test_negative_readings_rejected(self):
        with self.assertRaises(ValueError):
            make_swatch("X", "bad", (-1.0,) + BASE[1:])

    def test_make_swatch_coerces(self):
        swatch = make_swatch("A1", "ochre", [int(v) for v in BASE], gloss=25)
        self.assertEqual(len(swatch.bands), BAND_COUNT)
        self.assertEqual(swatch.gloss, 25)


class SignatureTests(unittest.TestCase):
    def test_brightness_does_not_change_the_shade(self):
        dim = make_swatch("A1", "ochre", BASE, gloss=22)
        bright = make_swatch("A2", "ochre bright", scaled(BASE, 2.0), gloss=27)
        self.assertEqual(spectral_signature(dim), spectral_signature(bright))

    def test_different_curves_read_differently(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("B1", "slate", OTHER, gloss=22)
        self.assertNotEqual(spectral_signature(left), spectral_signature(right))

    def test_sheen_step_separates(self):
        low = make_swatch("A1", "ochre", BASE, gloss=8)
        high = make_swatch("A2", "ochre satin", BASE, gloss=44)
        self.assertNotEqual(spectral_signature(low), spectral_signature(high))

    def test_table_is_keyed_by_code(self):
        swatches = [
            make_swatch("A1", "ochre", BASE, gloss=22),
            make_swatch("B1", "slate", OTHER, gloss=22),
        ]
        table = signature_table(swatches)
        self.assertEqual(sorted(table), ["A1", "B1"])
        self.assertEqual(table["A1"], spectral_signature(swatches[0]))


class CompareTests(unittest.TestCase):
    def test_matches_ignores_brightness(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("A2", "ochre bright", scaled(BASE, 0.5), gloss=25)
        self.assertTrue(matches(left, right))

    def test_matches_rejects_other_curves(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("B1", "slate", OTHER, gloss=22)
        self.assertFalse(matches(left, right))

    def test_sheen_gap(self):
        left = make_swatch("A1", "ochre", BASE, gloss=22)
        right = make_swatch("A2", "ochre satin", BASE, gloss=45)
        self.assertEqual(sheen_gap(left, right), 23)


class TrayTests(unittest.TestCase):
    def setUp(self):
        self.tray = [
            make_swatch("A1", "ochre", BASE, gloss=22),
            make_swatch("B1", "slate", OTHER, gloss=22),
            make_swatch("A2", "ochre bright", scaled(BASE, 2.0), gloss=27),
            make_swatch("B2", "slate satin", OTHER, gloss=48),
        ]

    def test_unique_swatches_keeps_first(self):
        self.assertEqual([s.code for s in unique_swatches(self.tray)], ["A1", "B1", "B2"])

    def test_repeated_codes(self):
        self.assertEqual(repeated_codes(self.tray), ["A2"])

    def test_group_by_shade(self):
        groups = group_by_shade(self.tray)
        self.assertEqual(sorted(groups.values()), [["A1", "A2"], ["B1"], ["B2"]])

    def test_shade_count(self):
        self.assertEqual(shade_count(self.tray), 3)


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.book = [
            make_swatch("K1", "ochre", BASE, gloss=22),
            make_swatch("K2", "slate", OTHER, gloss=48),
        ]
        self.batch = [
            make_swatch("N1", "ochre bright", scaled(BASE, 2.0), gloss=27),
            make_swatch("N2", "slate matte", OTHER, gloss=12),
        ]

    def test_confirm_replacement(self):
        self.assertTrue(confirm_replacement(self.book[0], self.batch[0]))
        self.assertFalse(confirm_replacement(self.book[1], self.batch[1]))

    def test_partition_batch(self):
        known, fresh = partition_batch(self.book, self.batch)
        self.assertEqual(known, ["N1"])
        self.assertEqual(fresh, ["N2"])

    def test_batch_shades(self):
        self.assertEqual(len(batch_shades(self.batch)), 2)


if __name__ == "__main__":
    unittest.main()
