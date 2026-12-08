import unittest

from dripline.parser import ScheduleError, parse_schedule, windows_for_zone
from dripline.source import ScheduleSource

TEXT = """
# spring
zone north-lawn
  every mon,wed,fri at 06:00 for 25m
  every sat at 19:30 for 40m soak 4
zone hedge-row
  every tue,thu at 05:45 for 15m
"""


class ParserTests(unittest.TestCase):
    def test_zone_ids(self):
        plan = parse_schedule(TEXT)
        self.assertEqual(list(plan.zones), ["north-lawn", "hedge-row"])

    def test_window_count(self):
        plan = parse_schedule(TEXT)
        self.assertEqual(len(plan.zones["north-lawn"].windows), 3 + 4)
        self.assertEqual(len(plan.zones["hedge-row"].windows), 2)

    def test_soak_preserves_total_minutes(self):
        plan = parse_schedule(TEXT)
        saturday = [w for w in plan.windows if w.day == "sat"]
        self.assertEqual(sum(w.minutes for w in saturday), 40)
        self.assertEqual([w.minutes for w in saturday], [10, 10, 10, 10])

    def test_soak_inserts_gaps(self):
        plan = parse_schedule(TEXT)
        saturday = [w for w in plan.windows if w.day == "sat"]
        self.assertEqual([w.clock() for w in saturday][:2], ["19:30", "19:50"])

    def test_uneven_soak_spreads_remainder(self):
        plan = parse_schedule("zone x\n  every mon at 05:00 for 10m soak 4\n")
        self.assertEqual([w.minutes for w in plan.windows], [3, 3, 2, 2])

    def test_comments_and_blank_lines(self):
        plan = parse_schedule("# nothing\n\n   \n")
        self.assertEqual(plan.windows, [])

    def test_windows_for_zone(self):
        source = ScheduleSource("spring", TEXT)
        got = windows_for_zone(source, "hedge-row")
        self.assertEqual([w.day for w in got], ["tue", "thu"])

    def test_bad_day(self):
        with self.assertRaises(ScheduleError):
            parse_schedule("zone x\n  every funday at 06:00 for 5m\n")

    def test_statement_before_zone(self):
        with self.assertRaises(ScheduleError):
            parse_schedule("  every mon at 06:00 for 5m\n")

    def test_bad_duration(self):
        with self.assertRaises(ScheduleError):
            parse_schedule("zone x\n  every mon at 06:00 for 5\n")


if __name__ == "__main__":
    unittest.main()
