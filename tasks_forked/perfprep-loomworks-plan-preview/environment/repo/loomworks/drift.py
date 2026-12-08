"""Tension drift between a frame and the plan it should satisfy."""

from . import registry


def drift_rows(frame, plan):
    """Return ``(handle, drift)`` for every spec whose handle is mounted."""
    mounted = registry.build_handle_map(frame)
    rows = []
    for spec in plan.specs:
        key = registry.normalize_handle(spec.handle)
        strand = mounted.get(key)
        if strand is not None:
            rows.append((key, spec.tension - strand.tension))
    return rows


def worst_drift(frame, plan):
    """Return the drift row with the largest magnitude, or None."""
    rows = drift_rows(frame, plan)
    if not rows:
        return None
    return max(rows, key=lambda row: abs(row[1]))
