import unittest

from dyehouse import Bath, BathPool, draw_bath
from dyehouse.errors import BathError
from tests.fixtures import build_plant


class BathTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()
        self.recipe = self.plant.book.normalise("NAVY-114")
        self.vat = self.plant.floor.vat("JET-1")
        self.bath = Bath(self.recipe, self.vat)

    def test_key(self):
        self.assertEqual(self.bath.key, ("NAVY-114", "JET-1"))

    def test_depth_is_positive_and_capped(self):
        under = self.bath.depth(100.0)
        over = self.bath.depth(400.0)
        self.assertGreater(under, 0.0)
        self.assertGreater(under, over)

    def test_depth_rejects_empty_load(self):
        with self.assertRaises(BathError):
            self.bath.depth(0.0)

    def test_exhaustion_grows(self):
        self.assertLess(self.bath.exhaustion(10), self.bath.exhaustion(90))
        self.assertLessEqual(self.bath.exhaustion(600), 1.0)


class BathPoolTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()
        self.pool = BathPool()
        self.recipe = self.plant.book.normalise("ROSE-063")
        self.vat = self.plant.floor.vat("WINCH-A")

    def test_acquire_returns_a_usable_bath(self):
        bath = self.pool.acquire(self.recipe, self.vat)
        self.assertEqual(bath.key, ("ROSE-063", "WINCH-A"))
        self.assertEqual(self.pool.standing(), [("ROSE-063", "WINCH-A")])

    def test_drop_and_drain(self):
        self.pool.acquire(self.recipe, self.vat)
        self.pool.drop(self.recipe, self.vat)
        self.assertEqual(len(self.pool), 0)
        self.pool.acquire(self.recipe, self.vat)
        self.pool.drain()
        self.assertEqual(len(self.pool), 0)

    def test_draw_bath_resolves_shorthand(self):
        bath = draw_bath(self.plant, "navy", "jet-1")
        self.assertEqual(bath.key, ("NAVY-114", "JET-1"))

    def test_drawn_bath_matches_pooled_bath(self):
        drawn = draw_bath(self.plant, "ROSE-063", "WINCH-A")
        pooled = self.pool.acquire(self.recipe, self.vat)
        self.assertAlmostEqual(drawn.depth(120.0), pooled.depth(120.0))


if __name__ == "__main__":
    unittest.main()
