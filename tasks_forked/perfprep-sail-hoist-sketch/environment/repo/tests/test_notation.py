import unittest

from sail_loft.errors import SketchError
from sail_loft.notation import read_sketch


class ReadSketchTests(unittest.TestCase):
    def test_reads_required_fields(self):
        spec = read_sketch("LUFF 11\nLEECH 10\nFOOT 4.5\n")
        self.assertEqual(spec.luff, 11.0)
        self.assertEqual(spec.leech, 10.0)
        self.assertEqual(spec.foot, 4.5)
        self.assertEqual(spec.gores, 3)

    def test_reads_gores_and_ignores_comments(self):
        spec = read_sketch("# working jib\nLUFF 9\nLEECH 8.2\nFOOT 3.1\nGORES 4\n")
        self.assertEqual(spec.gores, 4)

    def test_rejects_empty(self):
        with self.assertRaises(SketchError):
            read_sketch("   \n")

    def test_rejects_unknown_token(self):
        with self.assertRaises(SketchError):
            read_sketch("LUFF 11\nLEECH 10\nFOOT 4\nROACH 0.2\n")

    def test_rejects_missing_field(self):
        with self.assertRaises(SketchError):
            read_sketch("LUFF 11\nFOOT 4\n")

    def test_rejects_non_positive(self):
        with self.assertRaises(SketchError):
            read_sketch("LUFF 0\nLEECH 10\nFOOT 4\n")
