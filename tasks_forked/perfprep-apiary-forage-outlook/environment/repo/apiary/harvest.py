"""Season forecasts for the hives."""

from .bloom import bloom_map_for


def hive_surplus(bloom, hive):
    """Forage above the hive's demand, summed over the season."""
    surplus = 0
    for day in bloom.days():
        spare = bloom.forage(hive.yard, day) - hive.demand
        if spare > 0:
            surplus += spare
    return surplus


def harvest_forecast(apiary):
    bloom = bloom_map_for(apiary)
    forecast = {}
    for hive in apiary.hives:
        forecast[hive.hive_id] = hive_surplus(bloom, hive)
    return forecast


def strongest_hives(apiary, limit=3):
    forecast = harvest_forecast(apiary)
    ranked = sorted(forecast.items(), key=lambda item: (-item[1], item[0]))
    return tuple(hive_id for hive_id, _ in ranked[:limit])
