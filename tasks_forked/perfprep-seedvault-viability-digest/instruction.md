## Viability digest

Curators want a per-chamber view of how the germination retesting programme is
tracking, so they can see at a glance which chambers have drifted.

Add a method to `ReportDesk` in `germplasm/reports.py`:

    viability_digest(as_of_day, retest_interval_days=1095)

It returns a list of dicts, one per chamber, sorted by chamber code ascending.

Rules:

- Chambers marked decommissioned are left out entirely.
- A chamber that is still in service appears even when it holds nothing.
- Quarantined lots do not count anywhere in this report.
- Each row carries exactly these keys:
  - `chamber` -- the chamber code
  - `label` -- the chamber label
  - `lots` -- how many lots the chamber holds
  - `overdue` -- how many of those lots were last tested at least
    `retest_interval_days` before `as_of_day`, i.e.
    `as_of_day - last_test_day >= retest_interval_days`
  - `next_due_day` -- the smallest `last_test_day + retest_interval_days`
    across the chamber's lots, or `None` when the chamber holds none
  - `weakest` -- the lowest `germination_pct` across the chamber's lots,
    rounded to one decimal place, or `None` when the chamber holds none

Keep to the conventions already used by the other methods on `ReportDesk`.
