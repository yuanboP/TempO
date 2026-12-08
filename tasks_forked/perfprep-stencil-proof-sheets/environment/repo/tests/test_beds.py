import unittest

from stencilworks.beds import Bed, BedPool, calibrate_grid


class BedTest(unittest.TestCase):
    def test_registration_table_has_one_entry_per_row(self):
        self.assertEqual(len(calibrate_grid(6, 5)), 5)

    def test_new_bed_starts_blank(self):
        bed = Bed(4, 3)
        self.assertEqual(bed.marked(), 0)
        self.assertEqual(len(bed.cells), 12)

    def test_clear_wipes_marks(self):
        bed = Bed(4, 3)
        bed.mark(5)
        self.assertEqual(bed.marked(), 1)
        bed.clear()
        self.assertEqual(bed.marked(), 0)


class BedPoolTest(unittest.TestCase):
    def test_borrow_returns_a_bed_of_the_asked_size(self):
        pool = BedPool()
        with pool.borrow(6, 2) as bed:
            self.assertEqual((bed.width, bed.height), (6, 2))

    def test_bed_goes_back_on_the_rack(self):
        pool = BedPool()
        with pool.borrow(6, 2) as bed:
            bed.mark(0)
        self.assertEqual(pool.racked(), 1)
        with pool.borrow(6, 2) as again:
            self.assertEqual(again.marked(), 0)
            self.assertIs(again, bed)

    def test_sizes_are_racked_apart(self):
        pool = BedPool()
        with pool.borrow(6, 2):
            pass
        with pool.borrow(2, 6):
            pass
        self.assertEqual(pool.racked(), 2)
        self.assertEqual(pool.dressed, 2)


if __name__ == "__main__":
    unittest.main()
