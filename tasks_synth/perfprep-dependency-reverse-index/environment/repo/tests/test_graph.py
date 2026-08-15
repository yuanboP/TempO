
import unittest

from depgraph import Graph, UnknownPackage
from depgraph.cycles import cyclic, in_a_cycle
from depgraph.report import depth_of, leaves, uses


def build():
    g = Graph()
    g.add("core")
    g.add("utils")
    g.add("http", ["core", "utils"])
    g.add("api", ["http"])
    g.add("cli", ["api", "utils"])
    return g


class TestGraph(unittest.TestCase):
    def test_dependencies(self):
        self.assertEqual(build().dependencies_of("cli"), ["api", "core", "http", "utils"])

    def test_unknown(self):
        with self.assertRaises(UnknownPackage):
            build().dependencies_of("nope")


class TestReport(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(depth_of(build(), "core"), 0)
        self.assertEqual(depth_of(build(), "cli"), 3)

    def test_leaves(self):
        self.assertEqual(leaves(build()), ["core", "utils"])

    def test_uses(self):
        self.assertTrue(uses(build(), "cli", "core"))
        self.assertFalse(uses(build(), "core", "cli"))


class TestCycles(unittest.TestCase):
    def test_none(self):
        self.assertEqual(cyclic(build()), [])

    def test_cycle(self):
        g = Graph()
        g.add("a", ["b"])
        g.add("b", ["a"])
        self.assertTrue(in_a_cycle(g, "a"))
        self.assertEqual(cyclic(g), ["a", "b"])


if __name__ == "__main__":
    unittest.main()
