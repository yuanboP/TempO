import unittest

from slateyard.advice import issue_agent_advice
from slateyard.royalty import issue_royalty_return
from slateyard.sealing import walk_bargain
from slateyard.wharf import issue_wharf_note
from tests.fixtures import make_bargain, make_slab


class TestWharf(unittest.TestCase):
    def test_note_carries_stamp(self):
        bargain = make_bargain("A1", "A2")
        note = issue_wharf_note(bargain)
        self.assertEqual(note.stamp, bargain.stamp)
        self.assertEqual(note.vessel, "Mair")
        self.assertEqual(note.slab_count, 2)
        self.assertEqual(note.destination, "Porthmadog")


class TestRoyalty(unittest.TestCase):
    def test_return_uses_same_stamp(self):
        bargain = make_bargain("A1", "A2")
        ret = issue_royalty_return(bargain)
        self.assertEqual(ret.stamp, bargain.stamp)
        self.assertEqual(ret.sett_id, bargain.sett_id)
        self.assertGreater(ret.pence_due, 0)

    def test_as_pounds_format(self):
        bargain = make_bargain("A1")
        ret = issue_royalty_return(bargain)
        text = ret.as_pounds()
        self.assertIn("l", text)
        self.assertIn("s", text)
        self.assertIn("d", text)


class TestAdvice(unittest.TestCase):
    def test_advice_stamp_and_veins(self):
        bargain = make_bargain("A1", "A2")
        bargain.slabs[1] = make_slab("A2", vein="Red Vein")
        advice = issue_agent_advice(bargain)
        self.assertEqual(advice.stamp, bargain.stamp)
        self.assertEqual(advice.veins, ("Old Vein", "Red Vein"))

    def test_over_thick_remark(self):
        bargain = make_bargain("A1")
        bargain.slabs[0] = make_slab("A1", thick=4)
        advice = issue_agent_advice(bargain)
        self.assertIn("over thick", advice.remarks)

    def test_notes_agree_on_stamp(self):
        bargain = make_bargain("X1", "X2", "X3")
        expected = walk_bargain(bargain.slabs)
        self.assertEqual(issue_wharf_note(bargain).stamp, expected)
        self.assertEqual(issue_royalty_return(bargain).stamp, expected)
        self.assertEqual(issue_agent_advice(bargain).stamp, expected)


if __name__ == "__main__":
    unittest.main()
