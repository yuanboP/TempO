"""Row-per-segment summaries of a rendered schedule."""

from .lookup import shelf_of


def summarize(schedule, profile):
    """Return one row per rendered segment of *schedule*."""
    rows = []
    for step in schedule:
        segment = step.segment
        rows.append(
            {
                "label": segment.label,
                "shelf": segment.shelf,
                "mode": segment.mode,
                "hold_minutes": segment.hold_minutes,
                "peak_c": step.peak_c,
                "shelf_mass": shelf_of(profile, segment.shelf).mass,
            }
        )
    return rows


def total_hold(schedule):
    """Minutes the schedule spends holding."""
    return round(sum(step.segment.hold_minutes for step in schedule), 3)


def hottest(schedule):
    """The rendered segment with the highest peak."""
    return max(schedule, key=lambda step: step.peak_c)
