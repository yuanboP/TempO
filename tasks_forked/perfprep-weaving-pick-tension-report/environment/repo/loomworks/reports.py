"""Reports over planned runs."""

from .drafts import float_grade


def run_summary(run, registry):
    rows = []
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        picks = run.picks_for(draft_id)
        rows.append(
            {
                "draft_id": draft_id,
                "picks": len(picks),
                "steps_used": sorted({p.step for p in picks}),
                "worst_float": max(plan.floats[p.step] for p in picks),
            }
        )
    return rows


def shaft_load_report(run, registry):
    rows = []
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        picks = run.picks_for(draft_id)
        rows.append(
            {
                "draft_id": draft_id,
                "lifted_ends": sum(plan.lift_counts[p.step] for p in picks),
                "grade": float_grade(max(plan.floats[p.step] for p in picks)),
            }
        )
    return rows
