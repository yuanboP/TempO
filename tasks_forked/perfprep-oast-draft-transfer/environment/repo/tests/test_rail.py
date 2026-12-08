import unittest

from oast.floor import assemble_rail
from oast.marks import GrowerMark
from oast.rail import find_pocket_by_mark, survey_rail


def sample_floor():
    return assemble_rail(
        "east",
        [
            ("a", "Wye/2024/A1", "fuggle", 9.0, 1),
            ("b", "Fuggle Hall/2024/F2", "golding", 8.4, 2),
            ("c", "Kentish/2024/K3", "challenger", 10.1, 3),
        ],
    )


class RailTests(unittest.TestCase):
    def test_survey_maps_every_mark(self):
        floor = sample_floor()
        hanging = survey_rail(floor.head)
        self.assertEqual(len(hanging), 3)
        self.assertEqual(hanging[GrowerMark("Wye", 2024, "A1")].pocket_id, "a")
        self.assertEqual(hanging[GrowerMark("FuggleHall", 2024, "F2")].pocket_id, "b")

    def test_find_by_mark_walks_until_match(self):
        floor = sample_floor()
        found = find_pocket_by_mark(floor.head, GrowerMark("Kentish", 2024, "K3"))
        self.assertEqual(found.pocket_id, "c")

    def test_find_missing(self):
        floor = sample_floor()
        self.assertIsNone(
            find_pocket_by_mark(floor.head, GrowerMark("Pilgrim", 2019, "Z9"))
        )


if __name__ == "__main__":
    unittest.main()
