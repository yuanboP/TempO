import unittest

from slateyard.models import Bargain, Slab
from tests.fixtures import make_bargain, make_slab


class TestSlab(unittest.TestCase):
    def test_face_area(self):
        slab = make_slab("A1", length=20, width=10)
        self.assertEqual(slab.face_area(), 200)

    def test_payload_changes_with_mark(self):
        a = make_slab("A1")
        b = make_slab("A2")
        self.assertNotEqual(a.payload(), b.payload())

    def test_payload_includes_vein(self):
        a = make_slab("A1", vein="Old Vein")
        b = make_slab("A1", vein="Red Vein")
        self.assertNotEqual(a.payload(), b.payload())


class TestBargain(unittest.TestCase):
    def test_counts_and_face(self):
        bargain = make_bargain("A1", "A2", "A3")
        self.assertEqual(bargain.slab_count(), 3)
        self.assertEqual(bargain.face_total(), 3 * 24 * 12)

    def test_stamp_stable_across_reads(self):
        bargain = make_bargain("A1", "A2")
        first = bargain.stamp
        second = bargain.stamp
        self.assertEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_different_slabs_different_stamp(self):
        a = make_bargain("A1", "A2")
        b = make_bargain("A1", "B9")
        self.assertNotEqual(a.stamp, b.stamp)

    def test_empty_bargain_has_stamp(self):
        empty = Bargain(
            sett_id="Cwt-y-bugail",
            bargain_no=1,
            vessel="Mair",
            destination="Porthmadog",
            slabs=[],
        )
        self.assertEqual(len(empty.stamp), 64)


if __name__ == "__main__":
    unittest.main()
