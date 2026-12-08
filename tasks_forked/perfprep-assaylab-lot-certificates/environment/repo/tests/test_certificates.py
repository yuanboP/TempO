import unittest

from assaylab.bench import Bench
from assaylab.certificates import build_row, classify, summarize
from assaylab.config import LabConfig, MethodLimits
from assaylab.samples import Sample


class ClassifyTest(unittest.TestCase):
    def test_edges_are_inside(self):
        limits = MethodLimits(0.1, 0.5)
        self.assertEqual(classify(0.1, limits), "in")
        self.assertEqual(classify(0.5, limits), "in")
        self.assertEqual(classify(0.09, limits), "low")
        self.assertEqual(classify(0.51, limits), "high")


class RowTest(unittest.TestCase):
    def setUp(self):
        self.config = LabConfig(limits={"uv": MethodLimits(0.0, 0.5)})
        self.bench = Bench(self.config)

    def test_row_rounds_to_four_places(self):
        sample = Sample("C1", "uv", 0.1234567)
        row = build_row(sample, self.bench.run(sample), self.config)
        self.assertEqual(row.value, round(row.value, 4))
        self.assertEqual(row.sample_id, "C1")

    def test_row_carries_the_flag(self):
        sample = Sample("C2", "uv", 0.9, 2.0)
        row = build_row(sample, self.bench.run(sample), self.config)
        self.assertEqual(row.flag, "high")


class SummarizeTest(unittest.TestCase):
    def test_summary_counts_and_flags(self):
        config = LabConfig(limits={"uv": MethodLimits(0.0, 0.5)})
        bench = Bench(config)
        samples = [Sample("S1", "uv", 0.1), Sample("S2", "uv", 0.9, 2.0)]
        rows = [build_row(s, bench.run(s), config) for s in samples]
        self.assertEqual(summarize(rows), {"uv": {"count": 2, "flagged": 1}})

    def test_summary_of_nothing_is_empty(self):
        self.assertEqual(summarize([]), {})


if __name__ == "__main__":
    unittest.main()
