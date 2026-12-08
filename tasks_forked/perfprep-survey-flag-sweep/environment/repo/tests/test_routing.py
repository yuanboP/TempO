import unittest

from codebook.routing import Step, branch_counts, reachable, route_wave

FLOW = [
    Step("Q10", "age < 18"),
    Step("Q20", "employed == 1"),
    Step("Q99"),
]

RECORDS = [
    {"age": 15, "employed": 0},
    {"age": 40, "employed": 1},
    {"age": 40, "employed": 0},
    {},
]


class RoutingTests(unittest.TestCase):
    def test_route_wave_picks_the_first_matching_branch(self):
        assert route_wave(RECORDS, FLOW) == ["Q10", "Q20", "Q99", "Q99"]

    def test_reachable_lists_every_match(self):
        assert reachable({"age": 15, "employed": 1}, FLOW) == ["Q10", "Q20", "Q99"]

    def test_branch_counts(self):
        assert branch_counts(RECORDS, FLOW) == {"Q10": 1, "Q20": 1, "Q99": 2}


if __name__ == "__main__":
    unittest.main()
