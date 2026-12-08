"""Warp beam and reed arithmetic."""


def sett_check(run, registry, reed_dents=10):
    """Ends-per-dent and peak lift for every draft the run touches."""
    rows = []
    for draft_id in run.draft_ids():
        draft = registry.draft(draft_id)
        plan = registry.plan_for(draft_id)
        ends = draft.end_count()
        rows.append(
            {
                "draft_id": draft_id,
                "ends": ends,
                "ends_per_dent": round(ends / reed_dents, 3),
                "peak_lift": max(plan.lift_counts),
            }
        )
    return rows


def beam_load(run, registry):
    """Total lifted ends across the run, per draft."""
    rows = []
    for draft_id in run.draft_ids():
        draft = registry.draft(draft_id)
        plan = registry.plan_for(draft_id)
        total = sum(plan.lift_counts[p.step] for p in run.picks_for(draft_id))
        rows.append({"draft_id": draft_id, "shafts": draft.shafts, "lifted": total})
    return rows
