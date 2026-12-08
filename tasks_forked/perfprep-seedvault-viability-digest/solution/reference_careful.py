"""Apply the careful reference implementation."""

import os

METHOD = """
    def viability_digest(self, as_of_day, retest_interval_days=1095):
        # Per-chamber state of the germination retesting programme.
        by_chamber = group_by_chamber(self._mirror.lots())
        rows = []
        for chamber in self._mirror.chambers():
            if chamber.decommissioned:
                continue
            held = active(by_chamber.get(chamber.code, ()))
            overdue = 0
            next_due_day = None
            weakest = None
            for lot in held:
                if as_of_day - lot.last_test_day >= retest_interval_days:
                    overdue += 1
                due = lot.last_test_day + retest_interval_days
                if next_due_day is None or due < next_due_day:
                    next_due_day = due
                if weakest is None or lot.germination_pct < weakest:
                    weakest = lot.germination_pct
            rows.append(
                {
                    "chamber": chamber.code,
                    "label": chamber.label,
                    "lots": len(held),
                    "overdue": overdue,
                    "next_due_day": next_due_day,
                    "weakest": None if weakest is None else round(weakest, 1),
                }
            )
        rows.sort(key=lambda row: row["chamber"])
        return rows
"""

path = os.path.join("germplasm", "reports.py")
with open(path) as handle:
    source = handle.read().rstrip("\n")
with open(path, "w") as handle:
    handle.write(source + "\n" + METHOD.strip("\n") + "\n")
print("applied careful ->", path)
