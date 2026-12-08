import unittest

from loomworks.compiler import compile_draft
from loomworks.drafts import Draft, DraftError, straight_twill


PLAIN = Draft("plain weave", 2, (0, 1, 0, 1), ((0,), (1,)), (0, 1))


class ShedProgramTests(unittest.TestCase):
    def test_shed_follows_tieup(self):
        program = compile_draft(PLAIN)
        self.assertEqual(program.shed(0), frozenset({0}))
        self.assertEqual(program.shed(1), frozenset({1}))

    def test_face_alternates(self):
        program = compile_draft(PLAIN)
        self.assertEqual(program.face(0), (True, False, True, False))
        self.assertEqual(program.face(1), (False, True, False, True))

    def test_treadling_repeats(self):
        program = compile_draft(PLAIN)
        self.assertEqual(program.face(2), program.face(0))
        self.assertEqual(program.shed(7), program.shed(1))

    def test_reports_shape(self):
        program = compile_draft(straight_twill(shafts=4, ends=12, picks=8))
        self.assertEqual(program.ends(), 12)
        self.assertEqual(program.picks(), 8)
        self.assertEqual(len(program), 8)

    def test_treadle_lookup(self):
        program = compile_draft(PLAIN)
        self.assertEqual(program.treadle(0), 0)
        self.assertEqual(program.treadle(3), 1)

    def test_bad_draft_rejected(self):
        with self.assertRaises(DraftError):
            compile_draft(Draft("bad", 4, (0, 1), ((),), (0,)))


if __name__ == "__main__":
    unittest.main()
