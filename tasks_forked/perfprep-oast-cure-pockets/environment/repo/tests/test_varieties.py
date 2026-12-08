import unittest

from oasting.varieties import known_varieties, origin_of, target_moisture


class VarietyTests(unittest.TestCase):
    def test_known_includes_fuggle(self):
        self.assertIn("Fuggle", known_varieties())

    def test_target_moisture(self):
        self.assertEqual(target_moisture("Saaz"), 0.08)
        self.assertEqual(target_moisture("Target"), 0.11)

    def test_origin(self):
        self.assertEqual(origin_of("Hallertau"), "Hallertau")

    def test_unknown(self):
        with self.assertRaises(KeyError):
            target_moisture("Nonsuch")


if __name__ == "__main__":
    unittest.main()
