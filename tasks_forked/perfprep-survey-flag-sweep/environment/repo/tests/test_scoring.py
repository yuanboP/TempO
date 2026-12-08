import unittest

from codebook.scoring import Scale, population_size, score_record, score_wave

SCALE = Scale(
    name="wellbeing",
    items=("w1", "w2", "w3"),
    population="age >= 18",
    weights={"w3": 2},
)

RECORDS = [
    {"age": 30, "w1": 1, "w2": 2, "w3": 3},
    {"age": 12, "w1": 5, "w2": 5, "w3": 5},
    {"age": 45, "w1": 1},
]


class ScoringTests(unittest.TestCase):
    def test_score_record_respects_population(self):
        assert score_record(RECORDS[0], SCALE) == 9
        assert score_record(RECORDS[1], SCALE) is None

    def test_score_wave_matches_score_record(self):
        assert score_wave(RECORDS, SCALE) == [
            score_record(record, SCALE) for record in RECORDS
        ]

    def test_population_size(self):
        assert population_size(RECORDS, SCALE) == 2


if __name__ == "__main__":
    unittest.main()
