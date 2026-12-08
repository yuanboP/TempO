import unittest

from caliper import specstore
from caliper.errors import UnknownModel


class SpecStoreTest(unittest.TestCase):
    def test_published_models(self):
        self.assertEqual(specstore.published_models(), ["MX-14", "MX-22", "QT-9"])

    def test_fragments_are_parsed(self):
        fragments = specstore.fetch_fragments("QT-9")
        self.assertEqual(len(fragments), 4)
        first = fragments[0]
        self.assertEqual(first["channel"], "torque")
        self.assertEqual(first["unit"], "Nm")
        self.assertAlmostEqual(first["nominal"], 4.25)
        self.assertEqual(first["revision"], 1)

    def test_fragments_are_detached_copies(self):
        fragments = specstore.fetch_fragments("QT-9")
        fragments[0]["nominal"] = 999.0
        self.assertAlmostEqual(specstore.fetch_fragments("QT-9")[0]["nominal"], 4.25)

    def test_unknown_model(self):
        with self.assertRaises(UnknownModel):
            specstore.fetch_fragments("ZZ-1")


if __name__ == "__main__":
    unittest.main()
