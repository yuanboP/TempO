import unittest

from belfry.loft import LoftCard
from belfry.sample import CATALOGUE


class LoftCardTests(unittest.TestCase):
    def setUp(self):
        self.card = LoftCard()
        self.card.replace(CATALOGUE)

    def test_has_and_bell(self):
        self.assertTrue(self.card.has("Gabriel"))
        self.assertEqual(self.card.bell("Gabriel").note, "F#5")
        self.assertIsNone(self.card.bell("MissingTom"))

    def test_in_ring(self):
        front = {b.mark for b in self.card.in_ring("front")}
        self.assertIn("Hilda", front)
        self.assertNotIn("Wilfrid", front)

    def test_replace_overwrites(self):
        self.card.replace(CATALOGUE[:2])
        self.assertEqual(len(self.card.all()), 2)
        self.assertFalse(self.card.has("Wulstan"))

    def test_put_and_drop(self):
        extra = CATALOGUE[0]
        self.card.drop("Gabriel")
        self.assertFalse(self.card.has("Gabriel"))
        self.card.put(extra)
        self.assertTrue(self.card.has("Gabriel"))

    def test_by_mark_is_a_copy(self):
        view = self.card.by_mark()
        view.clear()
        self.assertTrue(self.card.has("Gabriel"))


if __name__ == "__main__":
    unittest.main()
