import io
import os

TARGET = os.path.join("pressroom", "reports.py")

ADDITION = """

def ink_density_report(ctx, job):
    rows = []
    for page in job.pages:
        curve = profiles.curve_for(job.press_id, page.stock)
        rows.append(
            {"page": page.number, "density": round(curve.at(page.coverage) * 100.0, 3)}
        )
    return rows
"""

with io.open(TARGET, "a", encoding="utf-8") as handle:
    handle.write(ADDITION)
