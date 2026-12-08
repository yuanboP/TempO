import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bench import (
    Run,
    Session,
    assess,
    band_for,
    build_curve,
    load_profiles,
    render,
    verdict_code,
)
from bench.profiles import profile_named

READINGS = [1200.0, 1450.5, 980.0, 2100.25, 1710.0, 640.0]


class CurveTest(unittest.TestCase):
    def test_curve_is_stable(self):
        profile = profile_named("head-a")
        first = build_curve(profile)
        second = build_curve(profile)
        self.assertEqual(first, second)

    def test_curve_rises_with_raw(self):
        curve = build_curve(profile_named("head-b"))
        self.assertLess(curve.value(500.0), curve.value(2500.0))


class BandTest(unittest.TestCase):
    def test_bands(self):
        self.assertEqual(band_for(1.0, (2.0, 3.0)), "under")
        self.assertEqual(band_for(2.5, (2.0, 3.0)), "nominal")
        self.assertEqual(band_for(9.0, (2.0, 3.0)), "over")

    def test_code_is_clamped(self):
        self.assertEqual(verdict_code("over", 400.0), "O99")
        self.assertEqual(verdict_code("nominal", 0.0), "N00")


class RunTest(unittest.TestCase):
    def setUp(self):
        self.profile = profile_named("head-a")
        self.run = Run(self.profile, READINGS)

    def test_len_and_levels(self):
        self.assertEqual(len(self.run), len(READINGS))
        self.assertEqual(len(self.run.levels()), len(READINGS))

    def test_span_matches_peak_and_floor(self):
        self.assertAlmostEqual(
            self.run.span(), round(self.run.peak() - self.run.floor(), 4), places=3
        )

    def test_levels_agree_with_assess(self):
        for raw, level in zip(READINGS, self.run.levels()):
            self.assertEqual(assess(self.profile, raw).level, level)


class SessionTest(unittest.TestCase):
    def test_pooled_levels_concatenate(self):
        session = Session(profile_named("head-c"))
        session.add(READINGS[:3])
        session.add(READINGS[3:])
        pooled = session.pooled_levels()
        self.assertEqual(len(pooled), len(READINGS))
        self.assertEqual(pooled, session.runs[0].levels() + session.runs[1].levels())


class ReportTest(unittest.TestCase):
    def test_render_has_a_line_per_reading(self):
        run = Run(profile_named("head-b"), READINGS)
        text = render(run)
        self.assertIn("profile head-b", text)
        self.assertEqual(len(text.splitlines()), len(READINGS) + 3)


class CatalogTest(unittest.TestCase):
    def test_catalog_names_are_unique(self):
        names = [p.name for p in load_profiles()]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
