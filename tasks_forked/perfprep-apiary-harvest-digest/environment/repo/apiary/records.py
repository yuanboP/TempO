"""Record types passed around the apiary tooling."""

from collections import namedtuple

Hive = namedtuple("Hive", "hive_id yard_id easting northing")
Harvest = namedtuple("Harvest", "hive_id week frames")
Treatment = namedtuple("Treatment", "hive_id week agent_code")

BandYield = namedtuple("BandYield", "band hive_count total_frames")
BandTreatment = namedtuple("BandTreatment", "band hive_count agents")
BandDigest = namedtuple("BandDigest", "band hive_count total_frames mean_frames")


def hive(hive_id, yard_id, easting, northing):
    return Hive(str(hive_id), str(yard_id), int(easting), int(northing))


def harvest(hive_id, week, frames):
    return Harvest(str(hive_id), int(week), int(frames))


def treatment(hive_id, week, agent_code):
    return Treatment(str(hive_id), int(week), str(agent_code))
