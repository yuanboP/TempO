import unittest

from pressroom.jobs import build_job
from pressroom.reports import (
    is_single_profile,
    job_totals,
    profile_split,
    sheet_manifest,
)


def sample_job():
    return build_job(
        "T-9",
        [
            ("S000", "quarto", [(0, 0), (1, 2), (3, 5)], 2),
            ("S001", "folio", [(4, 4), (5, 9)], 5),
            ("S002", "quarto", [(7, 1)], 0),
        ],
    )


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.job = sample_job()

    def test_job_totals(self):
        self.assertEqual(
            job_totals(self.job), {"ticket": "T-9", "sheets": 3, "cells": 6}
        )

    def test_manifest(self):
        rows = sheet_manifest(self.job)
        self.assertEqual(rows[1], {"sheet": "S001", "profile": "folio", "cells": 2})

    def test_profile_split(self):
        self.assertEqual(profile_split(self.job), {"folio": 1, "quarto": 2})

    def test_single_profile(self):
        self.assertFalse(is_single_profile(self.job))
        self.assertTrue(is_single_profile(build_job("T-0", [])))


if __name__ == "__main__":
    unittest.main()
