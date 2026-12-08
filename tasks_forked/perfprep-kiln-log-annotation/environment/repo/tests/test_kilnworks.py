import unittest

from kilnworks import (
    AMBIENT_C,
    CurveLibrary,
    UnknownProfile,
    build_ramp,
    parse_log,
    parse_profile,
    setpoint_at,
    worst,
)
from kilnworks import analysis, preview
from kilnworks.logs import Reading

SIMPLE = "120/60/5"


class ProfileTests(unittest.TestCase):
    def test_parse_skips_blanks_and_comments(self):
        profile = parse_profile("p", "\n# lead in\n120/60/5\n\n")
        self.assertEqual(len(profile.segments), 1)
        self.assertEqual(profile.segments[0].hold_min, 5)

    def test_bad_line_rejected(self):
        with self.assertRaises(ValueError):
            parse_profile("p", "120/60")

    def test_zero_rate_rejected(self):
        with self.assertRaises(ValueError):
            parse_profile("p", "120/0/0")


class CurveTests(unittest.TestCase):
    def test_ramp_starts_at_ambient(self):
        table = build_ramp(parse_profile("p", SIMPLE))
        self.assertEqual(table[0], AMBIENT_C)

    def test_ramp_length_covers_climb_and_hold(self):
        table = build_ramp(parse_profile("p", SIMPLE))
        self.assertEqual(len(table), 1 + 100 + 5)
        self.assertEqual(table[-1], 120.0)

    def test_setpoint_clamps_both_ends(self):
        profile = parse_profile("p", SIMPLE)
        self.assertEqual(setpoint_at(profile, -4), AMBIENT_C)
        self.assertEqual(setpoint_at(profile, 10_000), 120.0)
        self.assertEqual(setpoint_at(profile, 50), 70.0)


class LibraryTests(unittest.TestCase):
    def test_stock_names(self):
        lib = CurveLibrary()
        self.assertIn("glaze-6", lib.names())

    def test_unknown(self):
        with self.assertRaises(UnknownProfile):
            CurveLibrary().profile("nope")

    def test_add_replaces_table(self):
        lib = CurveLibrary({"a": SIMPLE})
        first = lib.table_for("a")
        lib.add("a", "240/60/0")
        self.assertNotEqual(first[-1], lib.table_for("a")[-1])

    def test_table_is_stable(self):
        lib = CurveLibrary({"a": SIMPLE})
        self.assertIs(lib.table_for("a"), lib.table_for("a"))


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.lib = CurveLibrary({"a": SIMPLE})

    def test_total_minutes(self):
        self.assertEqual(analysis.total_minutes(self.lib, "a"), 105)

    def test_peak(self):
        self.assertEqual(analysis.peak_setpoint(self.lib, "a"), 120.0)

    def test_soak(self):
        self.assertEqual(analysis.soak_minutes(self.lib, "a"), 5)

    def test_steepest(self):
        minute, rate = analysis.steepest_climb(self.lib, "a")
        self.assertEqual(minute, 1)
        self.assertEqual(rate, 1.0)

    def test_element_load_positive(self):
        self.assertGreater(analysis.element_load(self.lib, "a"), 0.0)

    def test_quartz_crossing(self):
        lib = CurveLibrary()
        self.assertEqual(len(analysis.crosses_quartz(lib, "bisque-04")), 1)


class LogTests(unittest.TestCase):
    def test_parse_log(self):
        entries = parse_log("0,20\n# note\n10,31.5\n")
        self.assertEqual(entries[1].minute, 10)
        self.assertEqual(entries[1].observed_c, 31.5)

    def test_worst_of_empty(self):
        self.assertIsNone(worst([]))

    def test_worst_picks_largest_magnitude(self):
        readings = [Reading(1, 20.0, 21.0, -1.0), Reading(2, 30.0, 27.0, 3.0)]
        self.assertEqual(worst(readings).minute, 2)


class PreviewTests(unittest.TestCase):
    def test_describe(self):
        lib = CurveLibrary({"a": SIMPLE})
        self.assertIn("120C", preview.describe(lib, "a"))

    def test_spot_check(self):
        lib = CurveLibrary({"a": SIMPLE})
        self.assertEqual(preview.spot_check(lib, "a", 30), 50.0)

    def test_dry_run(self):
        self.assertEqual(preview.dry_run("t", SIMPLE, 100), 120.0)


if __name__ == "__main__":
    unittest.main()
