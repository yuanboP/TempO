"""Records kept about the apiary."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    """A patch of forage that blooms between two days of the season."""

    parcel_id: str
    yard: str
    species: str
    first_day: int
    last_day: int
    yield_per_day: int


@dataclass(frozen=True)
class Hive:
    """A hive standing in a yard, with a daily forage demand."""

    hive_id: str
    yard: str
    frames: int
    demand: int


@dataclass(frozen=True)
class Subscription:
    """A beekeeper who wants notices about one hive."""

    subscriber: str
    hive_id: str


class Apiary:
    """Everything the season is planned against."""

    def __init__(self, parcels, hives, subscriptions=()):
        self.parcels = tuple(parcels)
        self.hives = tuple(hives)
        self.subscriptions = tuple(subscriptions)
        self.hives_by_id = {hive.hive_id: hive for hive in self.hives}

    def yards(self):
        named = {parcel.yard for parcel in self.parcels}
        named.update(hive.yard for hive in self.hives)
        return tuple(sorted(named))

    def hives_in(self, yard):
        return tuple(hive for hive in self.hives if hive.yard == yard)


def hive_for(apiary, hive_id):
    return apiary.hives_by_id[hive_id]
