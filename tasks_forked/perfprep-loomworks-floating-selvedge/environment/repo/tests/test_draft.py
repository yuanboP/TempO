import unittest

from tests.sample import twill


class DraftTest(unittest.TestCase):
    def test_shape(self):
        draft = twill()
        self.assertEqual(draft.ends(), 8)
        self.assertEqual(draft.picks(), 4)
        self.assertEqual(draft.treadles(), 4)
        self.assertEqual(draft.shafts, 4)

    def test_shed_matches_tie_up(self):
        draft = twill()
        self.assertEqual(draft.shed().row(1),
                         (False, True, True, False, False, True, True, False))

    def test_floating_selvedge_adds_an_end_at_each_edge(self):
        draft = twill().with_floating_selvedge(True)
        self.assertEqual(draft.ends(), 10)
        self.assertEqual(draft.shafts, 5)
        row = draft.shed().row(0)
        self.assertTrue(row[0])
        self.assertTrue(row[-1])
        self.assertEqual(row[1:-1],
                         (True, True, False, False, True, True, False, False))

    def test_floating_selvedge_down(self):
        draft = twill().with_floating_selvedge(False)
        row = draft.shed().row(3)
        self.assertFalse(row[0])
        self.assertFalse(row[-1])

    def test_retreadled(self):
        draft = twill().retreadled((0, 0, 0))
        self.assertEqual(draft.picks(), 3)
        self.assertEqual(draft.shed().row(0), twill().shed().row(0))


if __name__ == "__main__":
    unittest.main()
