import unittest

from warpline.compiler import compile_draft
from warpline.draft import broken_diamond, plain_twill
from warpline.metrics import measure_ends


class CompileTest(unittest.TestCase):
    def test_row_count(self):
        stack = compile_draft(plain_twill())
        self.assertEqual(len(stack.rows), 15)

    def test_header(self):
        stack = compile_draft(plain_twill())
        self.assertEqual(stack.warp_ends, measure_ends(plain_twill().root))
        self.assertEqual(stack.name, "plain-twill")

    def test_offsets_are_monotonic_within_a_shaft(self):
        stack = compile_draft(plain_twill())
        seen = {}
        for row in stack.rows:
            prev = seen.get(row.shaft, -1)
            self.assertGreaterEqual(row.offset, prev)
            seen[row.shaft] = row.offset

    def test_repeat_strides(self):
        stack = compile_draft(plain_twill())
        firsts = [r.offset for r in stack.rows if r.tag == "a"]
        self.assertEqual(firsts, [4, 22, 40])

    def test_reed_row_per_band(self):
        stack = compile_draft(plain_twill())
        self.assertEqual([r.tag for r in stack.rows].count("unit"), 3)

    def test_shafts_used(self):
        stack = compile_draft(broken_diamond())
        self.assertEqual(stack.shafts_used(), [0, 1, 2, 3, 4])

    def test_punch_lines(self):
        stack = compile_draft(plain_twill())
        lines = stack.punch()
        self.assertEqual(len(lines), len(stack.rows))
        self.assertTrue(lines[0].startswith("cloth\t0\t0\t"))


if __name__ == "__main__":
    unittest.main()
