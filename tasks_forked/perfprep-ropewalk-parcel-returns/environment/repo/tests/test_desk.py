import unittest

from hawser.desk import proof_sample, splice_remnants, take_in_coil
from hawser.types import Yarn


def _yarns(*tags, fibre="hemp", denier=120):
    return [Yarn(tag=tag, fibre=fibre, denier=denier) for tag in tags]


class TakeInCoilTests(unittest.TestCase):
    def test_preserves_order_and_fields(self):
        yarns = _yarns("A", "B", "C", fibre="manila", denier=210)
        tickets = take_in_coil(yarns, lay="right")
        self.assertEqual([t.tag for t in tickets], ["A", "B", "C"])
        self.assertTrue(all(t.fibre == "manila" for t in tickets))
        self.assertTrue(all(t.lay == "right" for t in tickets))
        self.assertTrue(all(t.wrap is None for t in tickets))

    def test_one_hawser_for_the_coil(self):
        tickets = take_in_coil(_yarns("P", "Q", "R", "S"))
        ids = {t.hawser_id for t in tickets}
        self.assertEqual(len(ids), 1)
        self.assertTrue(list(ids)[0])

    def test_empty_coil(self):
        self.assertEqual(take_in_coil([]), [])

    def test_rejects_unknown_lay(self):
        with self.assertRaises(ValueError):
            take_in_coil(_yarns("Z"), lay="backhand")


class SpliceRemnantsTests(unittest.TestCase):
    def test_defaults_to_left_lay(self):
        tickets = splice_remnants(_yarns("r1", "r2", fibre="sisal", denier=80))
        self.assertEqual(len(tickets), 2)
        self.assertTrue(all(t.lay == "left" for t in tickets))
        self.assertEqual({t.hawser_id for t in tickets}, {tickets[0].hawser_id})

    def test_can_override_lay(self):
        tickets = splice_remnants(_yarns("r3"), lay="cable")
        self.assertEqual(tickets[0].lay, "cable")


class ProofSampleTests(unittest.TestCase):
    def test_one_ticket(self):
        yarn = Yarn("proof-1", "coir", 95)
        ticket = proof_sample(yarn)
        self.assertEqual(ticket.tag, "proof-1")
        self.assertEqual(ticket.fibre, "coir")
        self.assertEqual(ticket.lay, "right")
        self.assertIsNone(ticket.wrap)

    def test_left_hand_proof(self):
        ticket = proof_sample(Yarn("proof-2", "cotton", 70), lay="left")
        self.assertEqual(ticket.lay, "left")


if __name__ == "__main__":
    unittest.main()
