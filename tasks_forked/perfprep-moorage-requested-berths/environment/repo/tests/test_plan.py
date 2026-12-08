import unittest

from moorage.plan import (
    describe_assignment,
    explain_refusal,
    plan_calls,
    plan_summary,
    unmet_requests,
)
from moorage.records import Assignment, CallRequest, requests_from_rows

from fixtures import sample_quay, sample_requests


class PlanTests(unittest.TestCase):
    def test_one_assignment_per_request_in_order(self):
        quay = sample_quay()
        requests = sample_requests()
        plan = plan_calls(quay, requests)
        self.assertEqual(len(plan), len(requests))
        self.assertEqual([a.vessel for a in plan], [r.vessel for r in requests])

    def test_plain_requests_are_all_berthed(self):
        plan = plan_calls(sample_quay(), sample_requests())
        self.assertTrue(all(a.berth_code for a in plan))

    def test_unmet_requests_are_singled_out(self):
        quay = sample_quay()
        big = CallRequest("Leviathan", 500.0, 3.0)
        self.assertEqual(unmet_requests(quay, sample_requests() + [big]), (big,))

    def test_description_names_the_berth(self):
        quay = sample_quay()
        line = describe_assignment(quay, Assignment("Auk", "A-01", "ranked"))
        self.assertIn("A-01", line)
        self.assertIn("97.0", line)

    def test_description_handles_an_unberthed_call(self):
        quay = sample_quay()
        line = describe_assignment(quay, Assignment("Auk", None, "unberthed"))
        self.assertIn("no berth", line)

    def test_summary_has_a_line_per_request(self):
        quay = sample_quay()
        self.assertEqual(len(plan_summary(quay, sample_requests())), 4)


class RefusalTests(unittest.TestCase):
    def test_unknown_code(self):
        self.assertEqual(
            explain_refusal(sample_quay(), "Z-99", CallRequest("X", 1.0, 1.0)),
            "no such berth",
        )

    def test_too_long(self):
        self.assertEqual(
            explain_refusal(sample_quay(), "A-03", CallRequest("X", 200.0, 1.0)),
            "too long",
        )

    def test_too_deep(self):
        self.assertEqual(
            explain_refusal(sample_quay(), "A-03", CallRequest("X", 1.0, 20.0)),
            "too deep",
        )

    def test_services_missing(self):
        self.assertEqual(
            explain_refusal(
                sample_quay(), "A-03", CallRequest("X", 1.0, 1.0, ("crane",))
            ),
            "services missing",
        )

    def test_suitable(self):
        self.assertEqual(
            explain_refusal(sample_quay(), "A-03", CallRequest("X", 1.0, 1.0)),
            "berth is suitable",
        )


class RowTests(unittest.TestCase):
    def test_rows_become_requests(self):
        rows = [{"vessel": "Auk", "loa_m": "90", "draft_m": "9", "arrival": 2}]
        self.assertEqual(requests_from_rows(rows)[0].vessel, "Auk")
        self.assertEqual(requests_from_rows(rows)[0].loa_m, 90.0)
        self.assertIsNone(requests_from_rows(rows)[0].requested_berth)


if __name__ == "__main__":
    unittest.main()
