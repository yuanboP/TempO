
"""Physical measurement of a bin."""


class Reading:
    """What a probe returns: how full a bin is and when it was measured."""

    def __init__(self, level, moisture, taken_at):
        self.level = level
        self.moisture = moisture
        self.taken_at = taken_at

    def as_tuple(self):
        return (self.level, self.moisture, self.taken_at)

    def __eq__(self, other):
        return isinstance(other, Reading) and self.as_tuple() == other.as_tuple()

    def __repr__(self):
        return f"Reading({self.level}, {self.moisture})"


def take_reading(bin_id, contents):
    """Probe one bin: settle the sensor over each grain layer and read it off."""
    level = 0
    moisture = 0
    for layer in contents:
        level += layer["depth"]
        moisture += layer["depth"] * layer["moisture"]
    moisture = moisture / level if level else 0
    return Reading(level, round(moisture, 3), len(contents))
