import unittest

from crucible.fixtures import demo_batch, ragged_batch
from crucible.models import Batch
from crucible.report import (
    furnace_spread,
    heaviest_tags,
    mass_profile,
    stratum_tally,
    thin_strata,
)
from crucible.rules import StratumSpec


class Reports(unittest.TestCase):
    def setUp(self):
        self.batch = demo_batch(90)
        self.spec = StratumSpec(("family", "band"))

    def test_tally_sums_to_batch_size(self):
        tally = stratum_tally(self.batch, self.spec)
        self.assertEqual(sum(count for _n, count in tally), len(self.batch))

    def test_mass_profile_labels_match_tally(self):
        names = [n for n, _c in stratum_tally(self.batch, self.spec)]
        self.assertEqual([n for n, _m in mass_profile(self.batch, self.spec)], names)

    def test_heaviest_tags_are_real_tags(self):
        tags = set(self.batch.tags())
        for _name, tag in heaviest_tags(self.batch, self.spec):
            self.assertIn(tag, tags)

    def test_furnace_spread_is_positive(self):
        for _name, width in furnace_spread(self.batch, self.spec):
            self.assertGreaterEqual(width, 1)

    def test_thin_strata_on_ragged_docket(self):
        thin = thin_strata(ragged_batch(), StratumSpec(("family",)), floor=2)
        self.assertIn("unclassified", thin)

    def test_reports_on_empty_docket(self):
        empty = Batch("D-EMPTY", [])
        self.assertEqual(stratum_tally(empty, self.spec), ())
        self.assertEqual(mass_profile(empty, self.spec), ())
        self.assertEqual(heaviest_tags(empty, self.spec), ())
        self.assertEqual(thin_strata(empty, self.spec), ())


if __name__ == "__main__":
    unittest.main()
