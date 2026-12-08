"""Forage available in each yard, day by day."""

HORIZON = 60


class BloomMap:
    """Daily forage per yard across the horizon."""

    def __init__(self, table, yards):
        self._table = table
        self._yards = tuple(yards)

    def forage(self, yard, day):
        return self._table.get((yard, day), 0)

    def days(self):
        return range(HORIZON)

    def yards(self):
        return self._yards

    def season_total(self, yard):
        return sum(self.forage(yard, day) for day in self.days())


def build_bloom_map(parcels):
    table = {}
    yards = set()
    for parcel in parcels:
        yards.add(parcel.yard)
        last = min(parcel.last_day, HORIZON - 1)
        for day in range(parcel.first_day, last + 1):
            key = (parcel.yard, day)
            table[key] = table.get(key, 0) + parcel.yield_per_day
    return BloomMap(table, sorted(yards))


def bloom_map_for(apiary):
    return build_bloom_map(apiary.parcels)
