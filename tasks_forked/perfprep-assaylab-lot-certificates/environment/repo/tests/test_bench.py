import unittest

from assaylab.bench import Bench
from assaylab.config import LabConfig, MethodLimits
from assaylab.entry import assay
from assaylab.samples import Sample


class BenchTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(
            limits={"uv": MethodLimits(0.0, 0.9), "ir": MethodLimits(0.0, 1.2)}
        )
        self.bench = Bench(self.config)

    def test_same_method_lands_on_the_same_analyzer(self):
        first = self.bench.analyzer("uv")
        second = self.bench.analyzer("uv")
        self.assertIs(first, second)

    def test_different_methods_get_different_analyzers(self):
        self.assertIsNot(self.bench.analyzer("uv"), self.bench.analyzer("ir"))

    def test_standing_lists_methods_in_order(self):
        self.bench.analyzer("ir")
        self.bench.analyzer("uv")
        self.assertEqual(self.bench.standing(), ["ir", "uv"])

    def test_tear_down_clears_the_bench(self):
        self.bench.analyzer("uv")
        self.bench.tear_down()
        self.assertEqual(self.bench.standing(), [])

    def test_run_matches_the_single_sample_entry_point(self):
        sample = Sample("B7", "uv", 0.33, 1.5)
        self.assertEqual(self.bench.run(sample), assay(self.config, sample))


if __name__ == "__main__":
    unittest.main()
