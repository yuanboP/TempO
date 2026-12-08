"""Per-minute temperature traces and the readings taken from them."""

MAX_MINUTES = 60 * 96


def expand_curve(recipe):
    """Minute-by-minute chamber temperature for `recipe`, from first ramp."""
    trace = []
    temp = float(recipe.start_c)
    for seg in recipe.segments:
        per_minute = seg.rate_c_per_hour / 60.0
        if per_minute <= 0:
            temp = float(seg.target_c)
        elif seg.target_c >= temp:
            while temp < seg.target_c and len(trace) < MAX_MINUTES:
                temp = min(float(seg.target_c), temp + per_minute)
                trace.append(round(temp, 4))
        else:
            while temp > seg.target_c and len(trace) < MAX_MINUTES:
                temp = max(float(seg.target_c), temp - per_minute)
                trace.append(round(temp, 4))
        for _ in range(seg.hold_minutes):
            if len(trace) >= MAX_MINUTES:
                break
            trace.append(round(temp, 4))
    return tuple(trace)


def first_at(trace, celsius):
    """Index of the first minute at or above `celsius`, else None."""
    for index, reading in enumerate(trace):
        if reading >= celsius:
            return index
    return None


def peak_of(trace):
    return max(trace) if trace else None


def minutes_above(trace, celsius):
    return sum(1 for reading in trace if reading >= celsius)


def reading_at(trace, minute):
    if minute < 0 or minute >= len(trace):
        return None
    return trace[minute]
