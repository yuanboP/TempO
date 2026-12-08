import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kiln import library, report
from kiln.registry import ProfileRegistry
from kiln.schedule import Booking, Scheduler


class LibraryTests(unittest.TestCase):
    def test_known_profiles_sorted(self):
        self.assertEqual(library.known_profiles(), sorted(library.RAW_PROFILES))

    def test_inheritance_appends_segments(self):
        base = library.resolve_raw("bisque-base")
        child = library.resolve_raw("bisque-extended")
        self.assertEqual(len(child["segments"]), len(base["segments"]) + 1)
        self.assertEqual(child["cool_rate_c_per_hour"], base["cool_rate_c_per_hour"])

    def test_inheritance_overrides_scalars(self):
        child = library.resolve_raw("glaze-mid-vent")
        self.assertEqual(child["cool_rate_c_per_hour"], 220)
        self.assertEqual(
            child["segments"], library.resolve_raw("glaze-mid")["segments"]
        )

    def test_curve_starts_and_ends_cold(self):
        curve = library.compile_profile("lustre-low")
        self.assertEqual(curve.steps[0].minute, 0)
        self.assertEqual(curve.steps[0].target_c, 20)
        self.assertEqual(curve.steps[-1].target_c, 20)
        self.assertEqual(curve.total_minutes, len(curve.steps) - 1)

    def test_peak_matches_last_segment(self):
        self.assertEqual(library.compile_profile("glaze-mid").peak_c, 1220)
        self.assertEqual(library.compile_profile("salt-high").peak_c, 1290)
        self.assertEqual(library.compile_profile("bisque-extended").peak_c, 980)

    def test_venting_shortens_the_cool_leg(self):
        slow = library.compile_profile("glaze-mid")
        vented = library.compile_profile("glaze-mid-vent")
        self.assertEqual(slow.peak_c, vented.peak_c)
        self.assertLess(vented.total_minutes, slow.total_minutes)

    def test_setpoint_at_clamps_past_the_end(self):
        curve = library.curve_for("lustre-low")
        self.assertEqual(curve.setpoint_at(curve.total_minutes + 50), 20)
        with self.assertRaises(ValueError):
            curve.setpoint_at(-1)

    def test_unknown_profile_raises(self):
        with self.assertRaises(KeyError):
            library.compile_profile("no-such-profile")


class RegistryTests(unittest.TestCase):
    def test_curve_is_stable(self):
        reg = ProfileRegistry()
        self.assertIs(reg.curve("glaze-mid"), reg.curve("glaze-mid"))

    def test_preload_names(self):
        reg = ProfileRegistry(["glaze-mid", "lustre-low"])
        self.assertEqual(reg.loaded(), ["glaze-mid", "lustre-low"])

    def test_drop_then_reload(self):
        reg = ProfileRegistry(["salt-high"])
        reg.drop("salt-high")
        self.assertEqual(reg.loaded(), [])
        self.assertEqual(reg.total_minutes("salt-high"), reg.curve("salt-high").total_minutes)

    def test_known(self):
        reg = ProfileRegistry()
        self.assertTrue(reg.known("bisque-base"))
        self.assertFalse(reg.known("bisque-imaginary"))


def sample_bookings():
    return [
        Booking("p-001", "glaze-mid", "bay-a", 1),
        Booking("p-002", "lustre-low", "bay-a", 1),
        Booking("p-003", "salt-high", "bay-b", 2),
        Booking("p-004", "bisque-base", "bay-b", 1),
        Booking("p-005", "ghost-profile", "bay-a", 1),
    ]


class ScheduleTests(unittest.TestCase):
    def test_day_plan_orders_by_length(self):
        plan = Scheduler(sample_bookings()).day_plan(1)
        ids = [row[0] for row in plan]
        self.assertEqual(ids, ["p-001", "p-004", "p-002"])

    def test_bay_load_sums_known_profiles(self):
        sched = Scheduler(sample_bookings())
        expected = (
            library.compile_profile("glaze-mid").total_minutes
            + library.compile_profile("lustre-low").total_minutes
        )
        self.assertEqual(sched.bay_load("bay-a"), expected)

    def test_overruns(self):
        sched = Scheduler(sample_bookings())
        self.assertEqual(sched.overruns(100000), [])
        self.assertIn("p-003", sched.overruns(0))

    def test_unknown_profiles(self):
        self.assertEqual(Scheduler(sample_bookings()).unknown_profiles(), ["ghost-profile"])

    def test_add(self):
        sched = Scheduler([])
        sched.add(Booking("p-900", "lustre-low", "bay-c", 3))
        self.assertEqual(len(sched.bookings()), 1)


class ReportTests(unittest.TestCase):
    def test_profile_summary(self):
        self.assertTrue(report.profile_summary("glaze-mid").startswith("glaze-mid: peak 1220C"))

    def test_hold_table_covers_the_hold(self):
        rows = report.hold_table("salt-high")
        self.assertGreaterEqual(len(rows), 40)
        self.assertTrue(all(row[1] >= 1285 for row in rows))

    def test_cooling_note(self):
        self.assertIn("cools for", report.cooling_note("lustre-low"))


if __name__ == "__main__":
    unittest.main()
