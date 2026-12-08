import unittest

from kilnplan import Program, Segment, expand_segments, parse_program
from kilnplan.programs import ProgramSyntaxError

SOURCE = """
program: bisque
kiln: sk-1210
segment: warm, 200, 80, 15
segment: body, 600, 120, 0, 2
"""


class ProgramTests(unittest.TestCase):
    def test_parse_reads_repeat(self):
        program = parse_program(SOURCE)
        self.assertEqual(program.name, "bisque")
        self.assertEqual(program.kiln_id, "sk-1210")
        self.assertEqual(program.segments[1].repeat, 2)

    def test_parse_rejects_unknown_key(self):
        with self.assertRaises(ProgramSyntaxError):
            parse_program("program: x\nkiln: y\nramp: 3\n")

    def test_expand_numbers_occurrences(self):
        program = Program("p", "gt-9", (Segment("a", 100, 60, 0, 3),))
        self.assertEqual(
            [(o.position, o.occurrence) for o in expand_segments(program)],
            [(0, 1), (0, 2), (0, 3)],
        )


if __name__ == "__main__":
    unittest.main()
