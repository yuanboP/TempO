import unittest

from apiary import Frame, Placement, build_tag_index, frame_at_tag, free_slots


def sheet():
    return [
        Frame("A1", 0, "brood", 2100),
        Frame("A2", 1, "honey", 3300),
        Frame("A3", 2, "drawn", 900),
    ]


class TagIndexTest(unittest.TestCase):
    def test_maps_every_tag(self):
        index = build_tag_index(sheet())
        self.assertEqual(sorted(index), ["A1", "A2", "A3"])
        self.assertEqual(index["A2"].slot, 1)

    def test_duplicate_tag_keeps_lowest_slot(self):
        frames = [Frame("A1", 4, "honey"), Frame("A1", 1, "brood")]
        self.assertEqual(build_tag_index(frames)["A1"].slot, 1)


class PlacementTest(unittest.TestCase):
    def test_find_and_holds(self):
        p = Placement(sheet())
        self.assertEqual(p.find("A3").comb, "drawn")
        self.assertIsNone(p.find("Z9"))
        self.assertTrue(p.holds("A1"))
        self.assertFalse(p.holds("Z9"))

    def test_slot_of(self):
        p = Placement(sheet())
        self.assertEqual(p.slot_of("A2"), 1)
        self.assertIsNone(p.slot_of("Z9"))

    def test_len_and_iter(self):
        p = Placement(sheet())
        self.assertEqual(len(p), 3)
        self.assertEqual([f.tag for f in p], ["A1", "A2", "A3"])

    def test_occupied_slots(self):
        self.assertEqual(Placement(sheet()).occupied_slots(), [0, 1, 2])


class HelperTest(unittest.TestCase):
    def test_frame_at_tag(self):
        self.assertEqual(frame_at_tag(sheet(), "A2").weight_g, 3300)
        self.assertIsNone(frame_at_tag(sheet(), "Z9"))

    def test_free_slots(self):
        self.assertEqual(free_slots(sheet(), 5), [3, 4])


class FrameTest(unittest.TestCase):
    def test_rejects_unknown_comb(self):
        with self.assertRaises(ValueError):
            Frame("A1", 0, "wax")

    def test_rejects_negative_slot(self):
        with self.assertRaises(ValueError):
            Frame("A1", -1)


if __name__ == "__main__":
    unittest.main()
