import unittest

from assaylab.bench import Bench
from assaylab.samples import parse_samples
from assaylab.worklist import buckets, loadings, sample_ids


ROWS = [
    "S-3,IC-220,aqueous,1",
    "S-1,AA-114,aqueous,2",
    "S-2,IC-220,soil,1",
    "S-4,AA-114,aqueous,0",
    "S-5,IC-220,aqueous,3",
]


class WorklistTests(unittest.TestCase):
    def setUp(self):
        self.bench = Bench()
        self.samples = parse_samples(ROWS)

    def test_instruments_keep_first_seen_order(self):
        order = [entry[0] for entry in buckets(self.samples)]
        self.assertEqual(order, ["IC-220", "IC-220", "AA-114", "AA-114"])

    def test_bands_run_highest_first(self):
        bands = [entry[1] for entry in buckets(self.samples) if entry[0] == "IC-220"]
        self.assertEqual(bands, [3, 1])

    def test_members_are_id_ordered(self):
        band = [entry for entry in buckets(self.samples) if entry[1] == 1][0]
        self.assertEqual([item.sample_id for item in band[2]], ["S-2", "S-3"])

    def test_loading_dwell_scales_with_membership(self):
        found = [item for item in loadings(self.bench, self.samples) if item.priority == 1]
        self.assertEqual(found[0].dwell_ms, 280)

    def test_sample_ids_flattens(self):
        self.assertEqual(
            sorted(sample_ids(loadings(self.bench, self.samples))),
            ["S-1", "S-2", "S-3", "S-4", "S-5"],
        )

    def test_empty_input(self):
        self.assertEqual(buckets([]), [])
        self.assertEqual(loadings(self.bench, []), [])


if __name__ == "__main__":
    unittest.main()
