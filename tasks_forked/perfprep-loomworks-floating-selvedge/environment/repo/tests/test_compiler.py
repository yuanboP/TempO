import unittest

from loomworks import compile_shed
from tests.sample import twill


class CompileShedTest(unittest.TestCase):
    def test_one_row_per_treadle(self):
        program = compile_shed(twill())
        self.assertEqual(len(program), 4)
        self.assertEqual(program.ends, 8)

    def test_row_resolves_tie_up_against_threading(self):
        program = compile_shed(twill())
        self.assertEqual(
            program.row(0),
            (True, True, False, False, True, True, False, False),
        )
        self.assertEqual(
            program.row(2),
            (False, False, True, True, False, False, True, True),
        )

    def test_unknown_treadle(self):
        program = compile_shed(twill())
        with self.assertRaises(ValueError):
            program.row(9)


if __name__ == "__main__":
    unittest.main()
