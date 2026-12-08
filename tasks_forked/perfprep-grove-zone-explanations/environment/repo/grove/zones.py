"""Beds, their sensors, and the rule text attached to them."""


class Reading:
    """A sensor sample for one zone."""

    __slots__ = ("moisture", "temp", "rain_mm", "wind", "hours_since")

    def __init__(self, moisture, temp, rain_mm=0.0, wind=0.0, hours_since=0.0):
        self.moisture = float(moisture)
        self.temp = float(temp)
        self.rain_mm = float(rain_mm)
        self.wind = float(wind)
        self.hours_since = float(hours_since)

    def __repr__(self):
        return "Reading(moisture=%g, temp=%g)" % (self.moisture, self.temp)


class Zone:
    """One irrigation zone."""

    __slots__ = ("zone_id", "name", "rule_source", "area_m2")

    def __init__(self, zone_id, name, rule_source, area_m2=1.0):
        self.zone_id = zone_id
        self.name = name
        self.rule_source = rule_source
        self.area_m2 = float(area_m2)

    def __repr__(self):
        return "Zone(%r, %r)" % (self.zone_id, self.name)


def by_id(zones):
    return {zone.zone_id: zone for zone in zones}
