"""Reference implementation (careful): rewrites kilnplan/report.py in place."""

import io
import os

PATH = os.path.join("kilnplan", "report.py")

NEW_SOURCE = '"""Row-per-segment summaries of a rendered schedule."""\n\nfrom . import response\nfrom .lookup import shelf_of\n\n\ndef summarize(schedule, profile):\n    """Return one row per rendered segment of *schedule*."""\n    table = response.compile_response(profile)\n    rows = []\n    for step in schedule:\n        segment = step.segment\n        rows.append(\n            {\n                "label": segment.label,\n                "shelf": segment.shelf,\n                "mode": segment.mode,\n                "hold_minutes": segment.hold_minutes,\n                "peak_c": step.peak_c,\n                "shelf_mass": shelf_of(profile, segment.shelf).mass,\n                "hold_drift": round(\n                    segment.hold_minutes * table.lag[segment.shelf], 3\n                ),\n            }\n        )\n    return rows\n\n\ndef total_hold(schedule):\n    """Minutes the schedule spends holding."""\n    return round(sum(step.segment.hold_minutes for step in schedule), 3)\n\n\ndef hottest(schedule):\n    """The rendered segment with the highest peak."""\n    return max(schedule, key=lambda step: step.peak_c)\n'

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(NEW_SOURCE)

print("careful reference applied to " + PATH)
