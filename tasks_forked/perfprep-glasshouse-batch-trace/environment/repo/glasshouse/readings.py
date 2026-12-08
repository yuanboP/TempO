"""Sensor readings arriving from the glasshouse bays."""


class Reading:
    """One sensor sample.  ``tags`` is free-form and may be messily cased."""

    __slots__ = ("id", "bay", "tags", "celsius", "humidity")

    def __init__(self, id, bay, tags, celsius=20.0, humidity=50.0):
        self.id = id
        self.bay = bay
        self.tags = tuple(tags)
        self.celsius = celsius
        self.humidity = humidity

    def __repr__(self):
        return "Reading(%r, bay=%r, tags=%r)" % (self.id, self.bay, self.tags)


def from_rows(rows):
    """Build readings from ``(id, bay, tag-string, celsius, humidity)`` rows."""
    built = []
    for row in rows:
        rid, bay, tag_string, celsius, humidity = row
        built.append(Reading(rid, bay, tag_string.split("|"), celsius, humidity))
    return built
