import unittest

from assaykit import Bench
from assaykit.bench import UnknownProtocol
from assaykit.library import shipped

SAMPLE = {"absorbance": 1.2, "scatter": 0.4, "fluorescence": 2.0}


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.bench = Bench(shipped())

    def test_names(self):
        self.assertEqual(
            self.bench.names(), ("stain_panel", "turbidity_curve", "viscosity_screen")
        )

    def test_plan_is_stable(self):
        first = self.bench.plan_for("viscosity_screen")
        second = self.bench.plan_for("viscosity_screen")
        self.assertIs(first, second)

    def test_outline_reads_in_order(self):
        outline = self.bench.outline("turbidity_curve")
        self.assertEqual(len(outline), 7)
        self.assertIn("temper", outline[0])
        self.assertIn("read scatter", outline[-1])

    def test_run_reports_every_read(self):
        result = self.bench.run("viscosity_screen", SAMPLE)
        self.assertEqual(result.protocol, "viscosity_screen")
        self.assertEqual(len(result.readings), 2)
        self.assertEqual(set(result.by_channel()), {"absorbance"})

    def test_batch_matches_single_runs(self):
        samples = [SAMPLE, {"absorbance": 0.1}]
        batch = self.bench.run_batch("viscosity_screen", samples)
        singles = tuple(self.bench.run("viscosity_screen", s) for s in samples)
        self.assertEqual(batch, singles)

    def test_variant_changes_the_dose(self):
        base = self.bench.run("viscosity_screen", SAMPLE)
        tuned = self.bench.run_variant("viscosity_screen", {"buffer": 80}, SAMPLE)
        self.assertNotEqual(base.readings, tuned.readings)
        self.assertEqual(base.protocol, tuned.protocol)

    def test_variant_leaves_the_named_plan_alone(self):
        self.bench.run_variant("viscosity_screen", {"buffer": 80}, SAMPLE)
        self.assertEqual(self.bench.run("viscosity_screen", SAMPLE).readings,
                         Bench(shipped()).run("viscosity_screen", SAMPLE).readings)

    def test_install_replaces_the_plan(self):
        before = self.bench.duration("viscosity_screen")
        self.bench.install(
            "viscosity_screen",
            "protocol viscosity_screen\ndose buffer 10uL\nread absorbance 340nm\n",
        )
        self.assertNotEqual(before, self.bench.duration("viscosity_screen"))

    def test_uninstall(self):
        self.bench.uninstall("stain_panel")
        self.assertNotIn("stain_panel", self.bench.names())
        with self.assertRaises(UnknownProtocol):
            self.bench.run("stain_panel", SAMPLE)

    def test_deck_load_covers_the_library(self):
        load = self.bench.deck_load()
        self.assertEqual(set(load), set(self.bench.names()))
        self.assertTrue(all(v > 0 for v in load.values()))

    def test_stocked_reagents(self):
        self.assertIn("buffer", self.bench.stocked())


if __name__ == "__main__":
    unittest.main()
