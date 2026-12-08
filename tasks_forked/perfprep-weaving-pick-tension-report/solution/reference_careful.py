#!/usr/bin/env python3
"""Careful reference: resolve each draft's shed plan through the registry."""

import io

ADDITION = """

def pick_tension_report(run, registry):
    rows = []
    for pick in run.picks:
        draft = registry.draft(pick.draft_id)
        plan = registry.plan_for(pick.draft_id)
        raised = plan.lift_counts[pick.step]
        ends = draft.end_count()
        rows.append(
            {
                "pick": pick.index,
                "draft_id": pick.draft_id,
                "step": pick.step,
                "raised": raised,
                "max_float": plan.floats[pick.step],
                "tension": round(run.base_tension * (1 + raised / ends), 4),
            }
        )
    return rows
"""

path = "loomworks/reports.py"
with io.open(path, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def pick_tension_report" in source:
    raise SystemExit("pick_tension_report already present")
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(source.rstrip("\n") + "\n" + ADDITION)
print("patched", path)
