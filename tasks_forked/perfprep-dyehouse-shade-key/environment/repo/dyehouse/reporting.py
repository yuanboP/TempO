"""Human-readable run sheets."""

from .calibration import blend_index

HEADER = "lot        recipe  fabric  metres  litres   vessels  minutes"


def _line(record):
    return "{:<10} {:<7} {:<7} {:>6} {:>7} {:>8} {:>8}".format(
        record["lot_id"],
        record["recipe_id"],
        record["fabric"],
        record["metres"],
        record["litres"],
        record["vessels"],
        record["total_minutes"],
    )


def run_sheet(records):
    lines = [HEADER]
    for record in records:
        lines.append(_line(record))
    return "\n".join(lines)


def calibration_notes(bundles):
    notes = {}
    for recipe_id, bundle in sorted(bundles.items()):
        notes[recipe_id] = {
            "code": bundle.code,
            "peak": bundle.peak,
            "blend_index": blend_index(bundle),
        }
    return notes
