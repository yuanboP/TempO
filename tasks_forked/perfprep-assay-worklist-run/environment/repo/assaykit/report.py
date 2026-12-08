"""Rendering readings for the day sheet."""

FLAG_ORDER = ("ok", "low", "high", "saturated")


def format_reading(reading):
    """One reading as a day-sheet line."""
    return "%-10s %10.4f  %s" % (
        reading.sample_id,
        reading.concentration,
        reading.flag,
    )


def summarise(readings):
    """Count readings by flag, in day-sheet order."""
    counts = {flag: 0 for flag in FLAG_ORDER}
    for reading in readings:
        counts.setdefault(reading.flag, 0)
        counts[reading.flag] += 1
    return counts


def format_run(profile, readings):
    """Render a whole run as text."""
    lines = ["profile: %s" % (profile,)]
    lines.extend(format_reading(reading) for reading in readings)
    counts = summarise(readings)
    lines.append(
        "totals: "
        + ", ".join("%s=%d" % (flag, counts[flag]) for flag in FLAG_ORDER)
    )
    return "\n".join(lines)
