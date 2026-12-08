import unittest

from ropewalk.catalog import mill_table
from ropewalk.desk import line_for, note_for, spec_for
from ropewalk.strands import ticket_note
from ropewalk.yarns import UnlaidYarn, Yarn


class DeskTests(unittest.TestCase):
    def setUp(self):
        self.table = mill_table()

    def test_line_for_sample_window(self):
        yarn = Yarn("hemp", 400, "S")
        line = line_for(self.table, yarn)
        self.assertEqual(line.yarn, yarn)
        self.assertEqual(line.spec.fiber, "hemp")
        self.assertEqual(line.spec.tex_lo, 200)
        self.assertEqual(line.spec.wax, "tallow")
        self.assertEqual(line.note, ticket_note(yarn, line.spec))

    def test_spec_and_note_agree_with_line(self):
        yarn = Yarn("nylon", 900, "Z")
        line = line_for(self.table, yarn)
        self.assertEqual(spec_for(self.table, yarn), line.spec)
        self.assertEqual(note_for(self.table, yarn), line.note)

    def test_unlaid_yarn_at_the_window(self):
        yarn = Yarn("hemp", 50, "S")
        with self.assertRaises(UnlaidYarn) as ctx:
            line_for(self.table, yarn)
        self.assertEqual(ctx.exception.yarn, yarn)


if __name__ == "__main__":
    unittest.main()
