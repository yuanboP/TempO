from apiary.link import DictTransport, LinkSession
from apiary.model import Hive, Yard


def build(specs):
    """Build (yard, session) from ``{hive_id: (frames, temp, hum, mass)}``."""
    hives = []
    table = {}
    for hive_id, (frames, temp, hum, mass) in specs.items():
        hives.append(Hive(hive_id, frames, 2023))
        table[hive_id] = (temp, hum, mass)
    return Yard("elm-row", hives), LinkSession(DictTransport(table))


SMALL = {
    "h-01": (10, 34.5, 55.0, 22.0),
    "h-02": (10, 30.0, 88.0, 4.0),
    "h-03": (8, 36.0, 60.0, 12.0),
}
