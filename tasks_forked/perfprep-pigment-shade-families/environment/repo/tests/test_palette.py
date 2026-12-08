import unittest

from palette import parse_swatch
from palette.catalog import sample_run
from palette.families import family_label, family_of, shade_key
from palette.match import render_batch, render_one
from palette.report import sample_book, value_ladder
from palette.sort import by_value, drift
from palette.spectra import BANDS, compile_lightbank


class SpectraTests(unittest.TestCase):
    def test_bank_is_normalised(self):
        bank = compile_lightbank("north-window")
        self.assertEqual(len(bank), BANDS)
        self.assertAlmostEqual(sum(bank), 1.0, places=9)

    def test_illuminants_differ(self):
        self.assertNotEqual(
            compile_lightbank("north-window"), compile_lightbank("candle")
        )


class MatchTests(unittest.TestCase):
    def test_parse_and_render(self):
        swatch = parse_swatch("A1", "ochre:3 + bone:1")
        self.assertEqual(swatch.total_parts(), 4)
        reading = render_one(swatch, "north-window")
        self.assertEqual(len(reading), 3)

    def test_batch_matches_single(self):
        run = sample_run(12)
        rendered = render_batch(run, "tungsten")
        for swatch in run:
            self.assertEqual(rendered[swatch.code], render_one(swatch, "tungsten"))

    def test_empty_batch(self):
        self.assertEqual(render_batch([], "overcast"), {})


class FamilyTests(unittest.TestCase):
    def test_key_and_label_agree(self):
        run = sample_run(20)
        rendered = render_batch(run, "overcast")
        for swatch in run:
            key = shade_key(rendered[swatch.code])
            self.assertEqual(family_label(key), family_of(swatch, "overcast"))

    def test_label_shape(self):
        self.assertEqual(family_label((2, 5, "neutral")), "V2-B5-neutral")


class ReportTests(unittest.TestCase):
    def test_sample_book_rows(self):
        run = sample_run(9)
        rows = sample_book(run, "north-window")
        self.assertEqual([row[0] for row in rows], [s.code for s in run])

    def test_value_ladder_covers_everything(self):
        run = sample_run(30)
        ladder = value_ladder(run, "candle", steps=4)
        flat = [code for slot in ladder for code in slot]
        self.assertEqual(sorted(flat), sorted(s.code for s in run))

    def test_value_ladder_empty(self):
        self.assertEqual(value_ladder([], "candle", steps=3), [[], [], []])


class SortTests(unittest.TestCase):
    def test_by_value_is_monotonic(self):
        run = sample_run(25)
        ordered = by_value(run, "tungsten")
        rendered = render_batch(run, "tungsten")
        values = [rendered[s.code][1] for s in ordered]
        self.assertEqual(values, sorted(values))

    def test_drift_is_signed(self):
        run = sample_run(15)
        shifts = drift(run, "candle", "north-window")
        self.assertEqual(len(shifts), len(run))
        self.assertTrue(any(abs(v) > 0 for v in shifts.values()))


if __name__ == "__main__":
    unittest.main()
