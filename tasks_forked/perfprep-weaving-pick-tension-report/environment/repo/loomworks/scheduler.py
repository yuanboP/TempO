"""Beat scheduling for a run."""

from .drafts import float_grade


def beat_order(run, registry):
    """(pick index, lifted ends) for every pick, in pick order."""
    beats = []
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        for pick in run.picks_for(draft_id):
            beats.append((pick.index, plan.lift_counts[pick.step]))
    beats.sort()
    return beats


def shuttle_changes(run):
    changes = 0
    previous = None
    for pick in run.picks:
        if previous is not None and pick.shuttle != previous:
            changes += 1
        previous = pick.shuttle
    return changes


def run_grade(run, registry):
    worst = 0
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        for pick in run.picks_for(draft_id):
            if plan.floats[pick.step] > worst:
                worst = plan.floats[pick.step]
    return float_grade(worst)
