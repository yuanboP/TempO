import unittest

from loomworks.drafts import Draft, straight_twill
from loomworks.proofing import (
    pick_line,
    shed_note,
    threading_line,
    treadle_letter,
    treadling_column,
)


PLAIN = Draft("plain weave", 2, (0, 1, 0, 1), ((0,), (1,)), (0, 1))


class PickLineTests(unittest.TestCase):
    def test_plain_weave_lines(self):
        self.assertEqual(pick_line(PLAIN, 0), "#.#.")
        self.assertEqual(pick_line(PLAIN, 1), ".#.#")

    def test_line_repeats(self):
        self.assertEqual(pick_line(PLAIN, 2), pick_line(PLAIN, 0))

    def test_twill_line(self):
        draft = straight_twill(shafts=4, ends=8, picks=4)
        self.assertEqual(pick_line(draft, 0), "##..##..")


class NoteTests(unittest.TestCase):
    def test_shed_note_is_one_based(self):
        self.assertEqual(shed_note(PLAIN, 0), "shafts 1")

    def test_treadle_letters(self):
        self.assertEqual(treadle_letter(0), "a")
        self.assertEqual(treadle_letter(3), "d")


class DiagramTests(unittest.TestCase):
    def test_threading_line(self):
        self.assertEqual(threading_line(PLAIN), "ABAB")

    def test_treadling_column(self):
        self.assertEqual(treadling_column(PLAIN), "ab")


if __name__ == "__main__":
    unittest.main()
