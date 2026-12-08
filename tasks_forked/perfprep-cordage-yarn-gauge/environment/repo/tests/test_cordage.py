import unittest

from cordage.catalog import known_alleys
from cordage.exceptions import UnknownAlley, UnknownFibre
from cordage.heckle import lot_from_heckle, mean_diameter
from cordage.jennies import align_jenny
from cordage.laying import lay_hawser, splice_eye
from cordage.orders import fill_order, order_held
from cordage.proof import certify_break, proof_coil, ticket_load
from cordage.serving import parcel_length_m, serve_parcel
from cordage.types import Coil, HawserOrder, YarnSample
from cordage.walk import Walk, sample_walk


def _coil(tag, strands=3, length_m=25.0, circumference_mm=48, fibre="hemp"):
    return Coil(tag, strands, length_m, circumference_mm, fibre)


class CatalogTests(unittest.TestCase):
    def test_known_alleys_match_sample_walk(self):
        walk = sample_walk()
        self.assertEqual(known_alleys(), walk.alleys())

    def test_unknown_fibre_from_heckle(self):
        with self.assertRaises(UnknownFibre):
            lot_from_heckle("x", [3.0], fibre="nylon")


class WalkTests(unittest.TestCase):
    def test_berth_named_returns_registered_alley(self):
        walk = sample_walk()
        berth = walk.berth_named("hemp-walk")
        self.assertEqual(berth.name, "hemp-walk")
        self.assertEqual(berth.lay, "Z")

    def test_unknown_alley(self):
        walk = sample_walk()
        with self.assertRaises(UnknownAlley):
            walk.berth_named("ghost-walk")

    def test_jenny_for_same_berth_same_object(self):
        walk = sample_walk()
        berth = walk.berth_named("north-alley")
        self.assertIs(walk.jenny_for(berth), walk.jenny_for(berth))

    def test_distinct_alleys_have_distinct_jennies(self):
        walk = sample_walk()
        north = walk.jenny_for(walk.berth_named("north-alley"))
        south = walk.jenny_for(walk.berth_named("south-alley"))
        self.assertNotEqual(north.serial, south.serial)
        self.assertIsNot(north, south)

    def test_empty_walk_has_no_alleys(self):
        walk = Walk([])
        self.assertEqual(walk.alleys(), [])
        with self.assertRaises(UnknownAlley):
            walk.berth_named("north-alley")


class LayingTests(unittest.TestCase):
    def test_lay_hawser_keeps_tag_and_fibre(self):
        walk = sample_walk()
        coil = _coil("H-14", fibre="manila")
        laid = lay_hawser(walk, "south-alley", coil)
        self.assertEqual(laid.tag, "H-14")
        self.assertEqual(laid.fibre, "manila")

    def test_splice_eye_uses_alley_jenny(self):
        walk = sample_walk()
        coil = _coil("E-2")
        job = splice_eye(walk, "wire-side", coil, throat_cm=18)
        jenny = walk.jenny_for(walk.berth_named("wire-side"))
        self.assertEqual(job.throat_cm, 18)
        self.assertEqual(job.jenny_serial, jenny.serial)

    def test_lay_unknown_alley(self):
        walk = sample_walk()
        with self.assertRaises(UnknownAlley):
            lay_hawser(walk, "no-such", _coil("x"))


class ServingTests(unittest.TestCase):
    def test_serve_parcel_shares_jenny_with_lay(self):
        walk = sample_walk()
        coil = _coil("S-9")
        laid = lay_hawser(walk, "north-alley", coil)
        job = serve_parcel(walk, "north-alley", laid, turns=12)
        jenny = walk.jenny_for(walk.berth_named("north-alley"))
        self.assertEqual(job.turns, 12)
        self.assertEqual(job.jenny_serial, jenny.serial)

    def test_parcel_length(self):
        coil = _coil("P-1", length_m=40.0)
        self.assertEqual(parcel_length_m(coil, 20), 20.0)


class ProofTests(unittest.TestCase):
    def test_proof_ticket_fields(self):
        walk = sample_walk()
        coil = _coil("T-3", strands=4, circumference_mm=50)
        ticket = proof_coil(walk, "north-alley", coil)
        self.assertEqual(ticket.coil_tag, "T-3")
        self.assertEqual(ticket.load_kn, 5.0)
        self.assertTrue(ticket.held)
        self.assertEqual(ticket_load(ticket), 5.0)

    def test_certify_break_matches_ticket(self):
        walk = sample_walk()
        coil = _coil("T-4", strands=3, circumference_mm=40)
        self.assertEqual(
            certify_break(walk, "south-alley", coil),
            proof_coil(walk, "south-alley", coil).held,
        )

    def test_repeated_proofs_share_serial(self):
        walk = sample_walk()
        tickets = [
            proof_coil(walk, "hemp-walk", _coil("R-%d" % i))
            for i in range(6)
        ]
        self.assertEqual(len({ticket.jenny_serial for ticket in tickets}), 1)


class OrderTests(unittest.TestCase):
    def test_fill_order_tickets_share_serial(self):
        walk = sample_walk()
        coils = tuple(_coil("C-%d" % i) for i in range(5))
        order = HawserOrder("WO-77", "north-alley", coils)
        laid, tickets = fill_order(walk, order)
        self.assertEqual(len(laid), 5)
        self.assertEqual(len({ticket.jenny_serial for ticket in tickets}), 1)
        self.assertTrue(order_held(walk, order))

    def test_fill_order_unknown_alley(self):
        walk = sample_walk()
        order = HawserOrder("WO-0", "ghost-walk", (_coil("z"),))
        with self.assertRaises(UnknownAlley):
            fill_order(walk, order)


class HeckleTests(unittest.TestCase):
    def test_lot_tags_and_mean(self):
        lot = lot_from_heckle("lotA", [3.0, 4.0, 5.0], fibre="sisal")
        self.assertEqual([sample.tag for sample in lot], ["lotA-00", "lotA-01", "lotA-02"])
        self.assertEqual(mean_diameter(lot), 4.0)
        self.assertTrue(all(sample.fibre == "sisal" for sample in lot))

    def test_mean_of_empty_lot(self):
        self.assertEqual(mean_diameter([]), 0.0)


class AlignJennyTests(unittest.TestCase):
    def test_align_jenny_proofs_a_coil(self):
        jenny = align_jenny("south-alley")
        ticket = jenny.proof(_coil("direct"))
        self.assertEqual(ticket.jenny_serial, jenny.serial)
        self.assertEqual(jenny.lay, "S")

    def test_align_jenny_unknown_alley(self):
        with self.assertRaises(UnknownAlley):
            align_jenny("ghost-walk")

    def test_twist_against_matches_register(self):
        jenny = align_jenny("north-alley")
        # 48 / 10 - 4.0 * 0.25 = 3.8
        self.assertEqual(jenny.twist_against(4.0, "hemp"), 3.8)


if __name__ == "__main__":
    unittest.main()
