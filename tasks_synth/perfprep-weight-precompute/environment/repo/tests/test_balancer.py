
import unittest

from balancer import Balancer, NoBackends
from balancer.plan import busiest, landing, share_of
from balancer.weights import Backend, cumulative, resolve, select


def backends():
    return [Backend("a", 1), Backend("b", 3)]


class TestWeights(unittest.TestCase):
    def test_cumulative(self):
        names, running, total = cumulative(backends())
        self.assertEqual(names, ["a", "b"])
        self.assertEqual(running, [1, 4])
        self.assertEqual(total, 4)

    def test_resolve(self):
        table = cumulative(backends())
        self.assertEqual(resolve(table, 0), "a")
        self.assertEqual(resolve(table, 1), "b")

    def test_select(self):
        self.assertEqual(select(backends(), 3), "b")

    def test_empty(self):
        self.assertIsNone(resolve(cumulative([]), 0))


class TestBalancer(unittest.TestCase):
    def test_rotation(self):
        b = Balancer()
        b.add("a", 1)
        b.add("b", 3)
        self.assertEqual([b.pick() for _ in range(4)], ["a", "b", "b", "b"])

    def test_remove(self):
        b = Balancer()
        b.add("a")
        b.add("b")
        b.remove("a")
        self.assertEqual(b.names(), ["b"])

    def test_no_backends(self):
        with self.assertRaises(NoBackends):
            Balancer().pick()


class TestPlan(unittest.TestCase):
    def test_share(self):
        self.assertEqual(share_of(backends(), "b"), 0.75)

    def test_busiest(self):
        self.assertEqual(busiest(backends()), "b")

    def test_landing(self):
        self.assertEqual(landing(backends(), 0), "a")


if __name__ == "__main__":
    unittest.main()
