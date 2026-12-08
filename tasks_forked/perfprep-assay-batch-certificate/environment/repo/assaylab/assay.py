"""Turning channel readings into a graded specimen record."""

WEIGHTS = {"optical": 0.5, "gravimetric": 0.3, "thermal": 0.2}
FLAG_GRADE = 8.0


def grade_of(readings):
    """Weighted grade, in grams per tonne, from a set of channel readings."""
    total = sum(readings[name] * weight for name, weight in WEIGHTS.items())
    return round(total, 3)


def certify_on(rig, specimen):
    """Read one specimen on an already-open rig and return its record."""
    readings = rig.read(specimen)
    grade = grade_of(readings)
    return {
        "tag": specimen.tag,
        "matrix": specimen.matrix,
        "mass_g": specimen.mass_g,
        "readings": readings,
        "grade": grade,
        "flagged": grade < FLAG_GRADE,
        "house": rig.calibration.house,
    }


def spread(records):
    """Difference between the highest and lowest grade in a set of records."""
    if not records:
        return 0.0
    grades = [r["grade"] for r in records]
    return round(max(grades) - min(grades), 3)
