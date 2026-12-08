import unittest

from apiary.findings import inspection_row, requeen_row, treatment_row
from apiary.hives import Hive, Observation
from apiary.lodging import lodge_inspection_round, lodge_requeen, lodge_treatment_run
from apiary.transport import Courier, seal_row
from apiary.yard import Yard, observations_by_tag


def sample_yard():
    return Yard(
        name="Coppice Bank",
        hives=[
            Hive("H-03", 3),
            Hive("H-01", 1, queen_marked=True),
            Hive("H-02", 2),
        ],
    )


class TestLodging(unittest.TestCase):
    def test_inspection_round_covers_only_visited_hives(self):
        yard = sample_yard()
        seen = observations_by_tag(
            [("H-01", Observation("brood", 4)), ("H-03", Observation("pest", 1))]
        )
        courier = Courier()
        receipt = lodge_inspection_round(courier, yard, seen, visited_on="2024-06-02")
        self.assertEqual(sorted(receipt.stamps), ["H-01", "H-03"])
        self.assertEqual(receipt.hive_count(), 2)

    def test_inspection_stamps_match_the_rows(self):
        yard = sample_yard()
        seen = observations_by_tag([("H-02", Observation("stores", 2))])
        courier = Courier()
        receipt = lodge_inspection_round(courier, yard, seen, visited_on="2024-06-02")
        expected = seal_row(inspection_row(yard.hive("H-02"), seen["H-02"], "2024-06-02"))
        self.assertEqual(receipt.stamps["H-02"], expected)

    def test_inspection_of_an_empty_round(self):
        courier = Courier()
        receipt = lodge_inspection_round(courier, sample_yard(), {}, visited_on="2024-06-02")
        self.assertEqual(receipt.stamps, {})
        self.assertEqual(courier.manifests, [])

    def test_treatment_run_sorted_by_slot(self):
        yard = sample_yard()
        courier = Courier()
        receipt = lodge_treatment_run(
            courier,
            yard,
            ["H-03", "H-01"],
            product="thymol",
            dose_g=12,
            applied_on="2024-08-01",
        )
        self.assertEqual(list(receipt.stamps), ["H-01", "H-03"])
        expected = seal_row(treatment_row(yard.hive("H-01"), "thymol", 12, "2024-08-01"))
        self.assertEqual(receipt.stamps["H-01"], expected)

    def test_requeen_lodges_a_single_row(self):
        yard = sample_yard()
        courier = Courier()
        receipt = lodge_requeen(
            courier, yard, "H-02", source="Buckfast nuc", done_on="2024-07-04"
        )
        expected = seal_row(requeen_row(yard.hive("H-02"), "Buckfast nuc", "2024-07-04"))
        self.assertEqual(receipt.stamp, expected)
        self.assertEqual(courier.manifests, [1])


if __name__ == "__main__":
    unittest.main()
