import unittest

from pressroom.folding import fold_depth, fold_plan
from pressroom.jobs import build_job
from pressroom.proofing import proof_bands, proof_keys
from pressroom.trimming import gutter, trim_margins


def sample_job():
    return build_job(
        "T-9",
        [
            ("S000", "quarto", [(0, 0), (1, 2), (3, 5)], 2),
            ("S001", "folio", [(4, 4), (5, 9)], 5),
            ("S002", "quarto", [(7, 1)], 0),
        ],
    )


class FloorTests(unittest.TestCase):
    def setUp(self):
        self.job = sample_job()

    def test_fold_plan_covers_every_sheet(self):
        self.assertEqual([n for n, _ in fold_plan(self.job)], ["S000", "S001", "S002"])

    def test_fold_depth(self):
        self.assertGreater(fold_depth(self.job, "S000"), 0)

    def test_trim_margins(self):
        margins = dict(trim_margins(self.job))
        self.assertEqual(sorted(margins), ["S000", "S001", "S002"])
        self.assertTrue(all(v >= 0.5 for v in margins.values()))

    def test_gutter(self):
        self.assertGreater(gutter(self.job, "folio"), 1.0)

    def test_proof_keys(self):
        keys = dict(proof_keys(self.job))
        self.assertEqual(keys["S001"], "folio/175/72x96")

    def test_proof_bands(self):
        self.assertEqual([p for p, _ in proof_bands(self.job, 3)], ["quarto", "folio"])


if __name__ == "__main__":
    unittest.main()
