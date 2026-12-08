import unittest

from assaylab import catalog, hardware, intake, readings


SAMPLES = [
    catalog.Sample("s-1", "steel", 12.0, 12.1),
    catalog.Sample("s-2", "brass", 9.0, 8.8),
    catalog.Sample("s-3", "titanium", 20.0, 20.4),
]


class ReadingsTest(unittest.TestCase):
    def setUp(self):
        hardware.BENCHES.stand_down()

    def test_material_factor_is_applied(self):
        profile = catalog.profile("alloy-a")
        bench = hardware.bench_for(profile)
        sample = SAMPLES[0]
        self.assertAlmostEqual(
            readings.corrected_on(bench, sample),
            round(bench.read(sample) * 1.02, 6),
            places=6,
        )

    def test_single_value_matches_bench_value(self):
        profile = catalog.profile("alloy-a")
        bench = hardware.bench_for(profile)
        for sample in SAMPLES:
            self.assertEqual(
                readings.corrected_value("alloy-a", sample),
                readings.corrected_on(bench, sample),
            )

    def test_deviation_is_relative(self):
        sample = catalog.Sample("s-9", "steel", 10.0, 10.0)
        self.assertAlmostEqual(readings.deviation(sample, 11.0), 0.1, places=9)

    def test_intake_record(self):
        record = intake.accept("alloy-a", SAMPLES[0])
        self.assertEqual(record["ident"], "s-1")
        self.assertEqual(record["material"], "steel")
        self.assertTrue(record["within"])

    def test_unknown_profile(self):
        with self.assertRaises(KeyError):
            readings.corrected_value("nope", SAMPLES[0])


if __name__ == "__main__":
    unittest.main()
