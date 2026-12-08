"""Compact preview of a program before it is rendered."""

from . import response


def preview_rows(profile, program):
    """One row per programmed segment, straight off the program."""
    table = response.compile_response(profile)
    rows = []
    for segment in program.segments:
        rows.append(
            {
                "label": segment.label,
                "settle": round(segment.hold_minutes * table.lag[segment.shelf], 3),
                "reach": round(segment.target_c * table.gain[segment.element], 3),
            }
        )
    return rows


def preview_totals(profile, program):
    """Settle and reach summed over a whole program."""
    rows = preview_rows(profile, program)
    return {
        "settle": round(sum(row["settle"] for row in rows), 3),
        "reach": round(sum(row["reach"] for row in rows), 3),
    }
