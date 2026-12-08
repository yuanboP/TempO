import unittest

from assaylab.config import LabConfig, MethodLimits
from assaylab.instrument import Analyzer, ladder_for
from assaylab.samples import Sample


class LadderTest(unittest.TestCase):
    def test_ladder_length_follows_config(self):
        self.assertEqual(len(ladder_for("uv", 6, 0.02)), 6)
        self.assertEqual(len(ladder_for("uv", 3, 0.02)), 3)

    def test_ladder_is_deterministic_per_method(self):
        self.assertEqual(ladder_for("uv", 5, 0.02), ladder_for("uv", 5, 0.02))
        self.assertNotEqual(ladder_for("uv", 5, 0.02), ladder_for("ir", 5, 0.02))


class AnalyzerTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(limits={"uv": MethodLimits(0.0, 0.9)})

    def test_measure_before_prime_is_refused(self):
        analyzer = Analyzer("uv", self.config)
        self.assertFalse(analyzer.primed)
        with self.assertRaises(RuntimeError):
            analyzer.measure(Sample("A1", "uv", 0.4))

    def test_measure_rejects_foreign_method(self):
        analyzer = Analyzer("uv", self.config)
        analyzer.prime()
        with self.assertRaises(ValueError):
            analyzer.measure(Sample("A1", "ir", 0.4))

    def test_dilution_scales_the_reading(self):
        analyzer = Analyzer("uv", self.config)
        analyzer.prime()
        single = analyzer.measure(Sample("A1", "uv", 0.4)).value
        double = analyzer.measure(Sample("A1", "uv", 0.8)).value
        self.assertAlmostEqual(double + self.config.blank_offset,
                               2 * (single + self.config.blank_offset), places=6)


if __name__ == "__main__":
    unittest.main()
