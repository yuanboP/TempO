import unittest

from verdigris import Emitter, Manifold
from verdigris import pressure, queries, report, schedule, topology


def sample():
    bed = Manifold(name="north-bed", inlet_kpa=240.0)
    bed.add(Emitter("B01", "rose", 1.5, 0.0, aliases=("west-head",)))
    bed.add(Emitter("B02", "rose", 2.0, 0.8))
    bed.add(Emitter("B03", "fern", 1.0, 1.6, aliases=("shade-1", "s1")))
    bed.add(Emitter("B04", "fern", 2.5, 0.4))
    return bed


class TopologyTests(unittest.TestCase):
    def test_canonical_tag_folds_punctuation_and_case(self):
        self.assertEqual(topology.canonical_tag(" b-01 "), "B01")
        self.assertEqual(topology.canonical_tag("West Head"), "WESTHEAD")

    def test_lookup_covers_aliases(self):
        lookup = topology.build_lookup(sample())
        self.assertIn("S1", lookup)
        self.assertEqual(lookup["S1"].emitter.tag, "B03")
        self.assertEqual(lookup["WESTHEAD"].emitter.tag, "B01")

    def test_distinct_is_one_record_per_emitter(self):
        lookup = topology.build_lookup(sample())
        self.assertEqual([r.emitter.tag for r in topology.distinct(lookup)],
                         ["B01", "B02", "B03", "B04"])

    def test_zones(self):
        self.assertEqual(topology.zones_of(sample()), ["fern", "rose"])


class PressureTests(unittest.TestCase):
    def test_elevation_reduces_factor(self):
        curve = pressure.compensation_curve(sample())
        self.assertLess(curve["B03"], curve["B01"])

    def test_zero_inlet_is_rejected(self):
        bad = Manifold(name="dry", inlet_kpa=0.0)
        with self.assertRaises(ValueError):
            pressure.compensation_curve(bad)

    def test_litres_rounds(self):
        self.assertEqual(pressure.litres(1.23456, 10), 12.346)


class QueryTests(unittest.TestCase):
    def test_zone_for_alias(self):
        self.assertEqual(queries.zone_for(sample(), "shade-1"), "fern")

    def test_unknown_tag(self):
        self.assertIsNone(queries.emitter_for(sample(), "nope"))
        self.assertIsNone(queries.delivery_of(sample(), "nope"))


class ScheduleTests(unittest.TestCase):
    def test_nightly_cycle_skips_unbudgeted_zones(self):
        rows = schedule.nightly_cycle(sample(), {"rose": 10})
        self.assertEqual([r["tag"] for r in rows], ["B01", "B02"])
        self.assertTrue(all(r["litres"] > 0 for r in rows))

    def test_rezone_plan_reports_rejects(self):
        out = schedule.rezone_plan(sample(), [("s1", "rose"), ("zz", "rose")])
        self.assertEqual(out["applied"], [{"tag": "B03", "from": "fern", "to": "rose"}])
        self.assertEqual(out["rejected"], ["zz"])

    def test_budget_for_zone(self):
        self.assertGreater(schedule.budget_for_zone(sample(), "fern", 10), 0.0)


class ReportTests(unittest.TestCase):
    def test_summary_groups_by_zone(self):
        rows = report.manifold_summary(sample())
        self.assertEqual([r["zone"] for r in rows], ["fern", "rose"])
        self.assertEqual([r["emitters"] for r in rows], [2, 2])

    def test_weakest(self):
        self.assertEqual(len(report.weakest_emitters(sample(), 2)), 2)


if __name__ == "__main__":
    unittest.main()
