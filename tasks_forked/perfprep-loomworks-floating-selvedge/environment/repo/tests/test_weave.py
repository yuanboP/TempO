import unittest

from loomworks import weave_cloth, pick_row, face_counts
from tests.sample import twill


class WeaveTest(unittest.TestCase):
    def test_weave_cloth(self):
        rows = weave_cloth(twill())
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0],
                         (True, True, False, False, True, True, False, False))
        self.assertEqual(rows[3],
                         (True, False, False, True, True, False, False, True))

    def test_pick_row(self):
        draft = twill()
        rows = weave_cloth(draft)
        for index in range(draft.picks()):
            self.assertEqual(pick_row(draft, index), rows[index])

    def test_face_counts(self):
        self.assertEqual(face_counts(twill()), (2, 2, 2, 2, 2, 2, 2, 2))


if __name__ == "__main__":
    unittest.main()
