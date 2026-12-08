import unittest

from moorage.allocation import assign_all, best_slot, compatible, utilisation
from moorage.quay import DuplicateBerth, Quay
from moorage.records import Berth, CallRequest

from fixtures import WALL, sample_quay, sample_requests


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.index = sample_quay().berth_index

    def test_length_is_measured_after_fendering(self):
        self.assertFalse(compatible(self.index["A03"], CallRequest("X", 78.0, 5.0)))
        self.assertTrue(compatible(self.index["A03"], CallRequest("X", 77.0, 5.0)))

    def test_draft_is_respected(self):
        self.assertFalse(compatible(self.index["A03"], CallRequest("X", 10.0, 8.5)))

    def test_services_may_be_named_by_alias(self):
        self.assertTrue(
            compatible(self.index["A02"], CallRequest("X", 10.0, 1.0, ("gantry",)))
        )
        self.assertFalse(
            compatible(self.index["A01"], CallRequest("X", 10.0, 1.0, ("gantry",)))
        )

    def test_best_slot_picks_the_tightest_fit(self):
        slot = best_slot(self.index, CallRequest("X", 60.0, 5.0), set())
        self.assertEqual(slot.berth.code, "A-03")


class AssignmentTests(unittest.TestCase):
    def test_results_come_back_in_input_order(self):
        quay = sample_quay()
        requests = sample_requests()
        plan = assign_all(quay, requests)
        self.assertEqual([a.vessel for a in plan], [r.vessel for r in requests])

    def test_no_berth_is_used_twice(self):
        plan = assign_all(sample_quay(), sample_requests())
        codes = [a.berth_code for a in plan if a.berth_code]
        self.assertEqual(len(codes), len(set(codes)))

    def test_reserved_berths_are_left_alone(self):
        plan = assign_all(sample_quay(), sample_requests(), reserved=["a-03"])
        self.assertNotIn("A-03", [a.berth_code for a in plan])

    def test_unberthable_request_is_marked(self):
        plan = assign_all(sample_quay(), [CallRequest("Titan", 400.0, 5.0)])
        self.assertEqual(plan[0].note, "unberthed")
        self.assertIsNone(plan[0].berth_code)

    def test_utilisation_is_a_share_of_the_wall(self):
        quay = sample_quay()
        plan = assign_all(quay, sample_requests())
        share = utilisation(quay, plan)
        self.assertTrue(0.0 < share <= 1.0)


class QuayTests(unittest.TestCase):
    def test_codes_are_listed_in_wall_order(self):
        self.assertEqual(
            sample_quay().codes(), ("A01", "A02", "A03", "B01", "B02")
        )

    def test_membership_ignores_spelling(self):
        self.assertTrue(sample_quay().has("a 01"))
        self.assertFalse(sample_quay().has("A-99"))

    def test_duplicate_berths_are_refused(self):
        with self.assertRaises(DuplicateBerth):
            Quay("Bad", list(WALL) + [Berth("A01", 10.0, 1.0)])


if __name__ == "__main__":
    unittest.main()
