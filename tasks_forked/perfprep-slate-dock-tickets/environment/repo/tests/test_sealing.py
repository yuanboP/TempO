import unittest

from slateyard.sealing import digest_slab, walk_bargain
from tests.fixtures import make_bargain, make_slab


class TestSealing(unittest.TestCase):
    def test_digest_is_hex(self):
        digest = digest_slab(make_slab("A1"))
        self.assertEqual(len(digest), 64)
        int(digest, 16)

    def test_walk_matches_bargain_stamp(self):
        bargain = make_bargain("A1", "A2", "A3")
        self.assertEqual(bargain.stamp, walk_bargain(bargain.slabs))

    def test_walk_order_matters(self):
        a = [make_slab("A1"), make_slab("A2")]
        b = [make_slab("A2"), make_slab("A1")]
        self.assertNotEqual(walk_bargain(a), walk_bargain(b))

    def test_empty_walk_stable(self):
        self.assertEqual(walk_bargain([]), walk_bargain([]))


if __name__ == "__main__":
    unittest.main()
