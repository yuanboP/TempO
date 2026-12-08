import unittest

from rivenloft.catalog import sample_tun
from rivenloft.shop import cut_list, quote


class ShopTests(unittest.TestCase):
    def test_quote(self):
        self.assertEqual(
            quote(sample_tun()),
            {"hoops": 2, "heading_run": 20, "run": 58},
        )

    def test_cut_list_clusters_only(self):
        rows = cut_list(sample_tun())
        self.assertEqual(rows, [("w1", 14), ("w2", 12), ("l1", 12)])


if __name__ == "__main__":
    unittest.main()
