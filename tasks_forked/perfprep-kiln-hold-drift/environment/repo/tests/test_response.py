import unittest

from kilnplan.fixtures import stock_profile
from kilnplan.response import compile_response
from kilnplan.lookup import element_gain, shelf_lag


class ResponseTableTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.table = compile_response(self.profile)

    def test_covers_every_shelf_and_element(self):
        self.assertEqual(self.table.shelves(), sorted(self.profile.shelf_ids()))
        self.assertEqual(self.table.elements(), sorted(self.profile.element_ids()))

    def test_values_are_positive(self):
        self.assertTrue(all(value > 0 for value in self.table.gain.values()))
        self.assertTrue(all(value > 0 for value in self.table.lag.values()))

    def test_compilation_is_deterministic(self):
        again = compile_response(self.profile)
        self.assertEqual(again.gain, self.table.gain)
        self.assertEqual(again.lag, self.table.lag)

    def test_lookups_match_the_table(self):
        self.assertEqual(shelf_lag(self.profile, "s3"), self.table.lag["s3"])
        self.assertEqual(element_gain(self.profile, "e2"), self.table.gain["e2"])


if __name__ == "__main__":
    unittest.main()
