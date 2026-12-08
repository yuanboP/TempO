import unittest

from millinery import atelier
from millinery.blocks import finishing_stand
from millinery.styles import STYLES


class TestCatalogue(unittest.TestCase):
    def test_known_styles(self):
        cards = atelier.catalogue()
        self.assertEqual(set(cards), {"mourning", "garden", "riding"})
        self.assertIsNot(cards, STYLES)

    def test_unknown_style_block(self):
        with self.assertRaises(ValueError):
            atelier.block_crown("cloche", 56)


class TestCrownAndBrim(unittest.TestCase):
    def test_block_crown_fields(self):
        work = atelier.block_crown("mourning", 56)
        self.assertEqual(work.style, "mourning")
        self.assertEqual(work.size_cm, 56)
        self.assertEqual(work.tip_shape, "tapered")
        self.assertEqual(work.height_cm, 14.0)
        self.assertEqual(work.stray_pins, [])
        self.assertTrue(any(mark.startswith("tip:") for mark in work.chalk))

    def test_set_brim_fields(self):
        work = atelier.set_brim("garden", 58)
        self.assertEqual(work.style, "garden")
        self.assertEqual(work.width_cm, 12.0)
        self.assertEqual(work.wire, "cane")
        self.assertEqual(work.stray_pins, [])

    def test_riding_round_trip(self):
        crown = atelier.block_crown("riding", 54)
        brim = atelier.set_brim("riding", 54)
        self.assertEqual(crown.size_cm, brim.size_cm)
        self.assertEqual(crown.stray_pins, [])
        self.assertEqual(brim.stray_pins, [])

    def test_jobs_leave_stand_wiped(self):
        atelier.block_crown("garden", 60)
        atelier.set_brim("garden", 60)
        for last in finishing_stand:
            if last.size_cm == 60:
                self.assertEqual(last.pins, [])
                self.assertEqual(last.chalk, [])


class TestFelt(unittest.TestCase):
    def test_receive_and_steam(self):
        lot = atelier.receive_lot("F-104", 92, "fur")
        self.assertEqual(lot.nap, "fur")
        body = atelier.steam_body("F-104", "mourning", 55)
        self.assertEqual(body.style, "mourning")
        self.assertEqual(body.size_cm, 55)
        self.assertEqual(body.nap, "fur")

    def test_unknown_lot(self):
        with self.assertRaises(ValueError):
            atelier.steam_body("missing", "garden", 56)

    def test_bad_nap(self):
        with self.assertRaises(ValueError):
            atelier.receive_lot("F-bad", 80, "wool")


class TestLining(unittest.TestCase):
    def test_cut_lining_garden_has_sweat(self):
        slip = atelier.cut_lining("garden", 58)
        self.assertEqual(slip.needle, 7)
        self.assertIn("sweat", slip.panels)
        self.assertEqual(slip.size_cm, 58)

    def test_cut_lining_riding_no_sweat(self):
        slip = atelier.cut_lining("riding", 54)
        self.assertNotIn("sweat", slip.panels)
        self.assertEqual(slip.needle, 8)

    def test_cut_veil_net_matches_row(self):
        net = atelier.cut_veil_net("mourning", 56)
        self.assertEqual(net.gathers, 8)
        self.assertEqual(net.circumference_cm, 56)
        garden = atelier.cut_veil_net("garden", 58)
        self.assertEqual(garden.gathers, 6)
        riding = atelier.cut_veil_net("riding", 54)
        self.assertEqual(riding.gathers, 10)

    def test_unknown_style_veil(self):
        with self.assertRaises(ValueError):
            atelier.cut_veil_net("boater", 56)


if __name__ == "__main__":
    unittest.main()
