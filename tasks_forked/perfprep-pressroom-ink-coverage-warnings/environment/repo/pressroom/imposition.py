"""Plans a press run: one entry per form on the job."""

from .plates import build_plate_set


def sheet_layout(form, plates):
    """How the form sits on the sheet."""
    across = max(1, len(form.pages) // 2)
    return {"across": across, "down": 2, "units": len(plates.units)}


def trim_marks(form, plates):
    """Trim marks, one per ink unit, in plate-set order."""
    return ["%s:%d" % (unit, form.index) for unit in plates.units]


def register_offsets(form, plates):
    """Register offset per unit at the mid-tone reference patch."""
    offsets = {}
    for unit in plates.units:
        offsets[unit] = round(plates.apply_gain(unit, 0.5) - 0.5, 6)
    return offsets


def plan_run(job):
    """Full plan for a booked job."""
    plates = build_plate_set(job.press, job.stock)
    entries = []
    for form in job.forms:
        entries.append(
            {
                "form": form.index,
                "layout": sheet_layout(form, plates),
                "marks": trim_marks(form, plates),
                "offsets": register_offsets(form, plates),
            }
        )
    return {
        "job": job.name,
        "press": job.press.name,
        "stock": job.stock.name,
        "forms": entries,
    }
