import unittest

from glasshouse.estate import build_registry
from glasshouse.pool import LinkPool


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.pool = LinkPool(build_registry())

    def tearDown(self):
        self.pool.shutdown()

    def test_lease_yields_a_usable_link(self):
        with self.pool.lease("m-a") as link:
            self.assertEqual(link.manifold.manifold_id, "m-a")
            self.assertIsInstance(link.sample(1), int)

    def test_lease_is_stable(self):
        with self.pool.lease("m-b") as first:
            pass
        with self.pool.lease("m-b") as second:
            pass
        self.assertIs(first, second)

    def test_held_tracks_manifolds(self):
        with self.pool.lease("m-a"):
            pass
        with self.pool.lease("m-c"):
            pass
        self.assertEqual(self.pool.held(), ("m-a", "m-c"))

    def test_drop_then_shutdown(self):
        with self.pool.lease("m-d"):
            pass
        self.pool.drop("m-d")
        self.assertEqual(self.pool.held(), ())


if __name__ == "__main__":
    unittest.main()
