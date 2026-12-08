"""Grade books and tolerance arithmetic."""


class SpecBook:
    """Maps a grade name to its per-element tolerance window."""

    def __init__(self, grades=None):
        self._grades = {name: dict(win) for name, win in (grades or {}).items()}

    def add(self, grade, window):
        self._grades[grade] = dict(window)

    def grades(self):
        return sorted(self._grades)

    def for_grade(self, grade):
        return dict(self._grades[grade])


def deviations(channels, spec):
    """Signed distance outside each tolerance window; 0.0 when inside."""
    out = {}
    for element in sorted(spec):
        low, high = spec[element]
        value = float(channels.get(element, 0.0))
        if value < low:
            out[element] = round(value - low, 4)
        elif value > high:
            out[element] = round(value - high, 4)
        else:
            out[element] = 0.0
    return out


def within_spec(devs):
    return all(value == 0.0 for value in devs.values())


def worst_deviation(devs):
    return max((abs(value) for value in devs.values()), default=0.0)
