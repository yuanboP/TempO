"""Ascii preview of a single draft, for the drafting bench."""


def draft_preview(draft, steps=4, width=48):
    plan = draft.shed_plan()
    rows = []
    for i in range(min(steps, plan.step_count())):
        shed = plan.shed(i)[:width]
        rows.append("".join("#" if up else "." for up in shed))
    return rows
