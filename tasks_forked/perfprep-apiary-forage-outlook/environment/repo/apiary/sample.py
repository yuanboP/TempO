"""A small season used by the tests."""

from .model import Apiary, Hive, Parcel, Subscription

SPECIES = ("clover", "borage", "lime", "heather", "phacelia")


def build_sample_apiary(yard_count=3, hives_per_yard=2, subscribers=4):
    parcels = []
    hives = []
    subscriptions = []
    for y in range(yard_count):
        yard = "yard-%d" % y
        for p in range(4):
            first = (y * 5 + p * 7) % 40
            parcels.append(
                Parcel(
                    parcel_id="%s-p%d" % (yard, p),
                    yard=yard,
                    species=SPECIES[(y + p) % len(SPECIES)],
                    first_day=first,
                    last_day=first + 9 + p,
                    yield_per_day=3 + ((y + p) % 4),
                )
            )
        for h in range(hives_per_yard):
            hives.append(
                Hive(
                    hive_id="%s-h%d" % (yard, h),
                    yard=yard,
                    frames=8 + h,
                    demand=4 + ((y + h) % 3),
                )
            )
    for i, hive in enumerate(hives):
        subscriptions.append(
            Subscription(subscriber="keeper-%d" % (i % subscribers), hive_id=hive.hive_id)
        )
    return Apiary(parcels, hives, subscriptions)
