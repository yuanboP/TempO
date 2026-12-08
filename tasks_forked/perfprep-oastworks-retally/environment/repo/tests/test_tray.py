import unittest

from oastworks.poke import Poke
from oastworks.tray import CoolingTray


def _pokes(*specs):
    out = []
    for variety, kg, kiln, cloth in specs:
        out.append(Poke(variety, kg, kiln, cloth))
    return out


class TrayTests(unittest.TestCase):
    def test_slate_maps_each_tally(self):
        pokes = _pokes(("Fuggle", 11.0, "east", 1), ("Goldings", 9.0, "east", 2))
        tray = CoolingTray(pokes, bay="north")
        slate = tray.tally_slate()
        self.assertEqual(set(slate), {"east/001", "east/002"})
        self.assertIs(slate["east/001"], pokes[0])
        self.assertIs(slate["east/002"], pokes[1])
        self.assertEqual(tray.bay, "north")

    def test_slate_keeps_first_on_clash(self):
        first = Poke("Fuggle", 11.0, "east", 1)
        second = Poke("Cascade", 8.0, "east", 1)
        tray = CoolingTray([first, second])
        self.assertIs(tray.tally_slate()["east/001"], first)

    def test_reload_replaces_slate(self):
        a = Poke("Fuggle", 11.0, "east", 1)
        b = Poke("Target", 7.0, "west", 4)
        tray = CoolingTray([a])
        tray.reload([b])
        self.assertEqual(list(tray.pokes), [b])
        self.assertEqual(set(tray.tally_slate()), {"west/004"})
        self.assertIs(tray.tally_slate()["west/004"], b)

    def test_empty_tray(self):
        tray = CoolingTray([])
        self.assertEqual(tray.tally_slate(), {})
        self.assertEqual(tray.pokes, [])
