"""Self-applying reference implementation."""

import os

PATH = os.path.join("meltworks", "reports.py")
MARKER = "\n\n# Verdicts and per-grade tallies"

ADDITION = """
# Verdicts and per-grade tallies for a docket that mixes grades.
def drift_report(entries):
    verdicts = [spot_check(grade_name, heat) for grade_name, heat in entries]
    by_grade = {}
    flagged = []
    for (grade_name, _heat), verdict in zip(entries, verdicts):
        tally = by_grade.setdefault(grade_name, {status: 0 for status in STATUSES})
        tally[verdict.status] += 1
        if verdict.status != "accept":
            flagged.append(verdict.heat_id)
    return {"verdicts": verdicts, "by_grade": by_grade, "flagged": flagged}
"""


def main():
    with open(PATH) as handle:
        source = handle.read()
    if MARKER in source:
        source = source.split(MARKER)[0]
    source = source.rstrip("\n") + "\n\n\n" + ADDITION.strip("\n") + "\n"
    with open(PATH, "w") as handle:
        handle.write(source)
    print("patched %s" % PATH)


if __name__ == "__main__":
    main()
