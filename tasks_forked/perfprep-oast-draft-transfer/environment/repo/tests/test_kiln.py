import unittest

from oast.floor import assemble_rail
from oast.kiln import bays_holding, collect_for_charge, moisture_within
from oast.marks import GrowerMark


def sample_floor():
    return assemble_rail(
        "east",
        [
            ("a", "Wye/2024/A1", "fuggle", 9.0, 1),
            ("b", "Wye/2024/A2", "fuggle", 11.5, 1),
            ("c", "Kentish/2024/K1", "golding", 8.2, 4),
            ("d", "Pilgrim/2023/P9", "cascade", 9.4, 4),
        ],
    )


class KilnTests(unittest.TestCase):
    def test_collect_splits_taken_and_missing(self):
        floor = sample_floor()
        taken, missing = collect_for_charge(
            floor,
            [
                GrowerMark("Wye", 2024, "A1"),
                GrowerMark("GoldingYard", 2020, "G1"),
                GrowerMark("Pilgrim", 2023, "P9"),
            ],
        )
        self.assertEqual([p.pocket_id for p in taken], ["a", "d"])
        self.assertEqual(missing, [GrowerMark("GoldingYard", 2020, "G1")])

    def test_moisture_within_filters(self):
        floor = sample_floor()
        ready = moisture_within(
            floor,
            [
                GrowerMark("Wye", 2024, "A1"),
                GrowerMark("Wye", 2024, "A2"),
                GrowerMark("Kentish", 2024, "K1"),
            ],
            8.5,
            10.0,
        )
        self.assertEqual([p.pocket_id for p in ready], ["a"])

    def test_bays_holding_groups(self):
        floor = sample_floor()
        grouped = bays_holding(
            floor,
            [
                GrowerMark("Wye", 2024, "A1"),
                GrowerMark("Kentish", 2024, "K1"),
                GrowerMark("Pilgrim", 2023, "P9"),
            ],
        )
        self.assertEqual(sorted(grouped), [1, 4])
        self.assertEqual([p.pocket_id for p in grouped[4]], ["c", "d"])


if __name__ == "__main__":
    unittest.main()
