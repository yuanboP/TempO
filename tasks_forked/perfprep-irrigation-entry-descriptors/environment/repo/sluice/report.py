"""Run summaries handed back to the district office."""

from .labels import channel_path, service_tier


def build_report(run):
    return {
        "channel": channel_path(run.locator),
        "district": run.locator.district,
        "tier": service_tier(run.locator),
        "operator": run.operator,
        "opened_at": run.opened_at,
        "entries": len(run.entries),
        "minutes_open": run.minutes_open(),
        "volume": run.volume(),
    }


def district_rollup(runs):
    rollup = {}
    for run in runs:
        bucket = rollup.setdefault(
            run.locator.district, {"runs": 0, "volume": 0.0, "channels": set()}
        )
        bucket["runs"] += 1
        bucket["volume"] += run.volume()
        bucket["channels"].add(channel_path(run.locator))
    return rollup
