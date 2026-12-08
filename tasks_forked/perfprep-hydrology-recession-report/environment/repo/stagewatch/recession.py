
"""Recession arithmetic for a falling limb."""


def recession_constant(values):
    """Mean ratio between neighbouring samples while the stage falls."""
    ratios = []
    for previous, following in zip(values, values[1:]):
        if previous > 0 and following < previous:
            ratios.append(following / previous)
    if not ratios:
        return None
    return round(sum(ratios) / len(ratios), 6)


def baseflow_index(values):
    """Lowest sample as a share of the mean sample."""
    if not values:
        return None
    mean = sum(values) / len(values)
    if mean <= 0:
        return None
    return round(min(values) / mean, 6)


def is_receding(values):
    """True when the limb ends lower than it started."""
    return len(values) >= 2 and values[-1] < values[0]


def slowest_recession(report):
    """The gauge id with the largest recession constant in *report*."""
    scored = [(entry["constant"], gauge_id) for gauge_id, entry in report.items()
              if entry["constant"] is not None]
    if not scored:
        return None
    return max(scored)[1]
