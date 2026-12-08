import unittest

from ropewalk.seize import seize_end
from ropewalk.tar import coat_tar

from tests.fixtures import sample_plan


class TestSeizeAndTar(unittest.TestCase):
    def test_seize_end_reads_strand_and_whorl(self):
        plan = sample_plan()
        seizing = seize_end(plan, "S-4", 6)
        self.assertEqual(seizing.key, "shroud")
        self.assertEqual(seizing.turns, 6)
        self.assertEqual(seizing.whorl, 7)

    def test_seize_unknown_mark_is_keyerror(self):
        plan = sample_plan()
        with self.assertRaises(KeyError):
            seize_end(plan, "ZZ", 2)

    def test_coat_tar_flags_already_tarred(self):
        plan = sample_plan()
        shroud = coat_tar(plan, "S-3", 2)
        self.assertEqual(shroud.key, "shroud")
        self.assertEqual(shroud.coats, 2)
        self.assertTrue(shroud.already_tarred)
        serving = coat_tar(plan, "V-9", 1)
        self.assertFalse(serving.already_tarred)


if __name__ == "__main__":
    unittest.main()
