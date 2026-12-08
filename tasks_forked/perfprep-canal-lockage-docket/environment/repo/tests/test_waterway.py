import unittest

from lockside.waterway import seed_flight


class WaterwayTests(unittest.TestCase):
    def test_seed_sizes(self):
        office, cottage, chambers, pounds = seed_flight(n_chambers=3)
        self.assertEqual(len(chambers), 3)
        self.assertEqual(len(pounds), 6)
        self.assertEqual(len(office.list_craft()), 18)
        self.assertEqual(len(cottage.held()), 18)

    def test_each_upstream_has_six_craft(self):
        office, _cottage, chambers, _pounds = seed_flight(n_chambers=2)
        for chamber in chambers:
            rows = office.list_craft(chamber.upstream_id)
            self.assertEqual(len(rows), 6)


if __name__ == "__main__":
    unittest.main()
