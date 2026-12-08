"""Summary reporting over a run of readings."""

from . import profiles


def drift_report(model_id, readings):
    """Return per-channel drift statistics for a run of readings.

    The report maps a channel name to ``{"count", "worst", "mean"}`` where the
    deviations are measured against the settled nominal for that channel.
    """
    profile = profiles.assemble_profile(model_id)

    buckets = {}
    for reading in readings:
        channel = profile.channels.get(reading["channel"])
        if channel is None:
            continue
        buckets.setdefault(channel.name, []).append(reading["value"] - channel.nominal)

    report = {}
    for name in sorted(buckets):
        deviations = buckets[name]
        report[name] = {
            "count": len(deviations),
            "worst": round(max(deviations, key=abs), 6),
            "mean": round(sum(deviations) / len(deviations), 6),
        }
    return report


def coverage(model_id, readings):
    """Return the channel names of ``model_id`` that the run never touched."""
    profile = profiles.assemble_profile(model_id)

    seen = {reading["channel"] for reading in readings}
    return [name for name in profile.channel_names() if name not in seen]
