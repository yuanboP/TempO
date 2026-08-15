
import unittest

from confload import MissingKey, load
from confload.cli import lines
from confload.query import any_matching, depth_of, leaf_count

DOCUMENT = {
    "server": {"host": "localhost", "port": 8080, "tls": {"enabled": True}},
    "log": {"level": "info"},
}


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.config = load(DOCUMENT)

    def test_get(self):
        self.assertEqual(self.config.get("server.port"), 8080)
        self.assertEqual(self.config.get("server.tls.enabled"), True)

    def test_missing(self):
        with self.assertRaises(MissingKey):
            self.config.get("server.nope")

    def test_keys_in_order(self):
        self.assertEqual(self.config.keys()[0], "server.host")
        self.assertEqual(len(self.config), 4)


class TestCli(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(lines(load(DOCUMENT))[0], "server.host = localhost")


class TestQuery(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(depth_of(load(DOCUMENT), "server.tls.enabled"), 3)

    def test_leaf_count(self):
        self.assertEqual(leaf_count(load(DOCUMENT)), 4)

    def test_any_matching(self):
        self.assertTrue(any_matching(load(DOCUMENT), "localhost"))
        self.assertFalse(any_matching(load(DOCUMENT), "nowhere"))


if __name__ == "__main__":
    unittest.main()
