import os

PATH = os.path.join("assay", "digest.py")
ANCHOR = "from .bands import severity"
IMPORTS = '\nfrom .calibration import calibration_context\nfrom .registry import evaluator_for'
BODY = 'def run_digest(schedule_id, station, readings):\n    """Summarise a run of raw readings, one entry per analyte."""\n    evaluator = evaluator_for(schedule_id)\n    context = calibration_context(station)\n    summary = {}\n    for reading in readings:\n        verdict = evaluator.apply(reading, context)\n        entry = summary.get(reading.analyte)\n        if entry is None:\n            entry = {"count": 0, "exceedances": 0, "worst_band": "clear"}\n            summary[reading.analyte] = entry\n        entry["count"] += 1\n        if verdict.exceeded:\n            entry["exceedances"] += 1\n        if severity(verdict.band) > severity(entry["worst_band"]):\n            entry["worst_band"] = verdict.band\n    return summary\n'

source = open(PATH).read()
if "def run_digest" in source:
    raise SystemExit("run_digest already present")
if ANCHOR not in source:
    raise SystemExit("anchor import line missing from assay/digest.py")
source = source.replace(ANCHOR, ANCHOR + IMPORTS, 1)
source = source.rstrip("\n") + "\n\n\n" + BODY
with open(PATH, "w") as handle:
    handle.write(source)
print("patched " + PATH)
