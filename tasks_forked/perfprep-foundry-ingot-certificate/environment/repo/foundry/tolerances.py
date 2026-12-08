"""Trace element ceilings the yard certifies against."""

GRADE_LIMITS = {
    "B240": {"S": 0.045, "P": 0.035, "Cu": 0.30},
    "B310": {"S": 0.030, "P": 0.025, "Cu": 0.20, "Sn": 0.020},
    "C120": {"S": 0.060, "P": 0.050},
    "C155": {"S": 0.050, "P": 0.040, "Cu": 0.35, "Ni": 0.15},
}


def limits_for(grade):
    return dict(GRADE_LIMITS.get(grade, {}))


def known_grades():
    return sorted(GRADE_LIMITS)


def ceiling(grade, element):
    return GRADE_LIMITS.get(grade, {}).get(element)
