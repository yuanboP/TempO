import unittest

from placard import proof, registry, run as run_mod


RUN = [
    {"stock": "VIT-140", "values": {"title": "Bowl"}},
    {"stock": "WAL-220", "values": {"title": "Chair"}},
    {"stock": "LON-310", "values": {}},
    {"stock": "PLI-090", "values": {"gallery": "3"}},
]


class RunTest(unittest.TestCase):
    def setUp(self):
        registry.clear()

    def test_describe_run(self):
        self.assertEqual(
            run_mod.describe_run(RUN),
            {"anodised plate": 1, "etched brass": 1, "matt board": 2},
        )

    def test_stock_codes(self):
        self.assertEqual(
            run_mod.stock_codes(RUN),
            ["LON-310", "PLI-090", "VIT-140", "WAL-220"],
        )

    def test_column_split(self):
        self.assertEqual(run_mod.column_split(RUN), {1: 2, 2: 2})

    def test_proof_plate(self):
        summary = proof.proof_plate(RUN[0])
        self.assertEqual(summary["columns"], 1)
        self.assertEqual(summary["groups"], ["provenance"])


if __name__ == "__main__":
    unittest.main()
