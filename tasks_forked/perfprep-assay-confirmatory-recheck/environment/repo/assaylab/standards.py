"""Raw calibrator readings held for each bench."""


class UnknownBench(KeyError):
    """Raised when a bench has no calibrator set on file."""


_LEVELS = (0.0, 1.0, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0)

_RESPONSE = {
    "bench-a": {"alt": (4.0, 5.0), "crp": (25.0, 5.0), "tsh": (60.0, 5.0), "k": (8.0, 5.0)},
    "bench-b": {"alt": (3.6, 7.5), "crp": (22.0, 4.0), "tsh": (55.0, 6.0), "k": (7.4, 3.0)},
    "bench-c": {"alt": (4.4, 4.0), "crp": (27.5, 6.0), "tsh": (64.0, 4.5), "k": (8.6, 6.0)},
}

# tiny fixed lot-to-lot drift, one entry per level, applied to every analyte
_DRIFT = (0.0, 0.12, -0.09, 0.15, -0.2, 0.25, -0.3, 0.4)


def _build(bench_id):
    points = []
    for analyte, (slope, intercept) in sorted(_RESPONSE[bench_id].items()):
        for index, level in enumerate(_LEVELS):
            points.append(
                {
                    "analyte": analyte,
                    "level": level,
                    "signal": intercept + slope * level + _DRIFT[index],
                }
            )
    return points


def bench_ids():
    """Every bench with a calibrator set on file."""
    return sorted(_RESPONSE)


def raw_points(bench_id):
    """Calibrator readings for one bench, as a list of plain dicts."""
    if bench_id not in _RESPONSE:
        raise UnknownBench(bench_id)
    return _build(bench_id)


def levels():
    """The nominal calibrator levels, in ascending order."""
    return list(_LEVELS)
