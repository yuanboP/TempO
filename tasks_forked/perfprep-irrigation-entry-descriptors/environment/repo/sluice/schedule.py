"""Watering windows derived from open runs."""

from .labels import channel_path, service_tier

TIER_SHARE = {"primary": 1.0, "secondary": 0.7, "tail": 0.4}


def window_plan(run, allowance_minutes):
    share = TIER_SHARE[service_tier(run.locator)]
    granted = int(allowance_minutes * share)
    used = run.minutes_open()
    return {
        "channel": channel_path(run.locator),
        "granted_minutes": granted,
        "used_minutes": used,
        "remaining_minutes": max(granted - used, 0),
    }


def order_by_tier(runs):
    return sorted(
        runs,
        key=lambda run: (-TIER_SHARE[service_tier(run.locator)], channel_path(run.locator)),
    )
