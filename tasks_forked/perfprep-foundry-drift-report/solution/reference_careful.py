"""Self-applying reference implementation."""

import os

PATH = os.path.join("meltworks", "reports.py")
MARKER = "\n\n# Verdicts and per-grade tallies"

ADDITION = """
# Verdicts and per-grade tallies for a docket that mixes grades.
def drift_report(entries):
    verdicts = []
    by_grade = {}
    flagged = []
    programs = {}
    for grade_name, heat in entries:
        program = programs.get(grade_name)
        if program is None:
            program = load(grade_name).program()
            programs[grade_name] = program
        verdict = program.run(heat)
        verdicts.append(verdict)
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
