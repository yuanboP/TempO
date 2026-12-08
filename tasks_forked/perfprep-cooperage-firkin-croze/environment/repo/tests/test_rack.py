import unittest

from cooperage import Cooperage, Cask
from cooperage.catalogue import house_cask
from cooperage.jig import CrozeJig
from cooperage.rack import JigRack
from cooperage.repair import recroze_after_scorch


class RackTests(unittest.TestCase):
    def test_take_give_returns_same_jig(self):
        rack = JigRack()
        jig = rack.take(540)
        self.assertIsInstance(jig, CrozeJig)
        ident = id(jig)
        rack.give(jig)
        again = rack.take(540)
        self.assertEqual(id(again), ident)

    def test_give_clears_chime_and_depth(self):
        rack = JigRack()
        jig = rack.take(420)
        jig.set_chime(20)
        jig.set_depth(9)
        rack.give(jig)
        again = rack.take(420)
        self.assertEqual(again.chime_inset, 0)
        self.assertEqual(again.depth, 1)

    def test_different_bilge_keeps_separate_jigs(self):
        rack = JigRack()
        a = rack.take(540)
        b = rack.take(700)
        self.assertIsNot(a, b)
        rack.give(a)
        rack.give(b)
        self.assertIs(rack.take(540), a)
        self.assertIs(rack.take(700), b)

    def test_idle_count_tracks_give_and_take(self):
        rack = JigRack()
        self.assertEqual(rack.idle_count(), 0)
        jig = rack.take(340)
        self.assertEqual(rack.idle_count(), 0)
        rack.give(jig)
        self.assertEqual(rack.idle_count(), 1)

    def test_repair_uses_the_bench_rack(self):
        coop = Cooperage()
        cask = house_cask("barrel")
        first = recroze_after_scorch(coop, cask, 24)
        second = recroze_after_scorch(coop, cask, 24)
        self.assertEqual(first, second)
        self.assertEqual(coop.rack.idle_count(), 1)

    def test_repair_accepts_odd_cask(self):
        coop = Cooperage()
        cask = Cask(
            kind="tun",
            bilge=900,
            inner_diameter=860,
            stave_thickness=30,
            stave_count=24,
        )
        groove = recroze_after_scorch(coop, cask, 32)
        self.assertEqual(groove.chime_inset, 32)
        self.assertEqual(groove.radius, 430)
        self.assertEqual(groove.depth, 28)


if __name__ == "__main__":
    unittest.main()
