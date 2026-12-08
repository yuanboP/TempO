import unittest

from glasshouse.estate import build_registry
from glasshouse.link import HandshakeError, TapError, ValveLink, connect
from glasshouse.manifolds import Manifold


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.registry = build_registry()
        self.manifold = self.registry.manifold("m-a")

    def test_connect_returns_open_link(self):
        link = connect(self.manifold)
        self.assertIsInstance(link.token, int)
        link.close()

    def test_unopened_link_refuses(self):
        link = ValveLink(self.manifold)
        with self.assertRaises(HandshakeError):
            link.sample(1)

    def test_old_firmware_refuses(self):
        stale = Manifold("m-x", "west.head", 12, 4)
        with self.assertRaises(HandshakeError):
            connect(stale)

    def test_readings_are_stable_across_links(self):
        first = connect(self.manifold)
        second = connect(self.manifold)
        for tap in range(1, self.manifold.taps + 1):
            self.assertEqual(first.sample(tap), second.sample(tap))
            self.assertEqual(first.position(tap), second.position(tap))

    def test_bad_tap(self):
        link = connect(self.manifold)
        with self.assertRaises(TapError):
            link.sample(99)

    def test_drive_changes_position(self):
        link = connect(self.manifold)
        link.drive(3, 40)
        self.assertEqual(link.position(3), 40)


if __name__ == "__main__":
    unittest.main()
