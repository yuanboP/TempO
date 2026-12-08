import os

PATH = os.path.join("assaylab", "reports.py")

BLOCK = """def recheck_report(samples, bench_id):
    \"\"\"Analytes whose band moves between a plain and a confirmatory read.\"\"\"
    compiled = curves.compile_curves(bench_id)
    rows = []
    for sample in samples:
        factor = matrix.confirm_factor(sample["matrix"])
        plain = grading.grade_with(sample, compiled)
        confirmed = grading.grade_with(sample, compiled, factor)
        shifts = []
        for analyte in sorted(plain["bands"]):
            before = plain["bands"][analyte]
            after = confirmed["bands"][analyte]
            if before != after:
                shifts.append(
                    {"analyte": analyte, "band": before, "confirm_band": after}
                )
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "confirm_factor": factor,
                "shifts": shifts,
            }
        )
    return rows
"""

text = open(PATH).read()
marker = "\n\ndef recheck_report"
if marker in text:
    text = text.split(marker)[0]
open(PATH, "w").write(text.rstrip() + "\n\n\n" + BLOCK)
print("applied careful reference to " + PATH)
