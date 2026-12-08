"""Bench-side verification of a run of readings."""

from . import profiles


def _classify(channel, value):
    if channel is None:
        return "unspecified"
    if abs(value - channel.nominal) <= channel.band:
        return "pass"
    return "fail"


def verify_run(model_id, readings):
    """Return a verdict string for every reading in the run, in order."""
    profile = profiles.assemble_profile(model_id)

    verdicts = []
    for reading in readings:
        channel = profile.channels.get(reading["channel"])
        verdicts.append(_classify(channel, reading["value"]))
    return verdicts


def failing_channels(model_id, readings):
    """Return the sorted channel names that produced at least one failure."""
    profile = profiles.assemble_profile(model_id)

    bad = set()
    for reading in readings:
        channel = profile.channels.get(reading["channel"])
        if _classify(channel, reading["value"]) == "fail":
            bad.add(reading["channel"])
    return sorted(bad)
