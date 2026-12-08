"""Turning a rack into a firing schedule."""


def firing_schedule(studio, pieces):
    """One segment per peak cone, slowest ramp and longest hold win."""
    book = studio.profile_book()
    segments = {}
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            continue
        ramp, hold = segments.get(found.peak_cone, (10 ** 6, 0))
        segments[found.peak_cone] = (
            min(ramp, found.ramp_c_per_hour),
            max(hold, found.hold_minutes),
        )
    return [
        {"cone": cone, "ramp_c_per_hour": ramp, "hold_minutes": hold}
        for cone, (ramp, hold) in sorted(segments.items())
    ]


def total_minutes(studio, pieces):
    """A rough wall time for the whole firing."""
    minutes = 0
    for segment in firing_schedule(studio, pieces):
        minutes += segment["hold_minutes"]
        minutes += int(60 * 20 / max(segment["ramp_c_per_hour"], 1))
    return minutes
