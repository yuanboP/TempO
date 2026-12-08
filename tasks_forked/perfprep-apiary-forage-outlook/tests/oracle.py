"""Grades apiary/notices.py: correctness first, then bloom maps built."""

import sys

sys.path.insert(0, ".")

import apiary.bloom as bloom_mod
import apiary.notices as notices_mod
from apiary.model import Apiary, Hive, Parcel, Subscription

HORIZON = bloom_mod.HORIZON
SUBSCRIPTIONS = 24


def make_apiary(seed=0):
    parcels = []
    hives = []
    subs = []
    yard_count = 6
    for y in range(yard_count):
        yard = "yard-%d" % (y + seed)
        for p in range(7):
            first = (y * 4 + p * 6 + seed) % 45
            parcels.append(
                Parcel(
                    parcel_id="%s-p%d" % (yard, p),
                    yard=yard,
                    species="s%d" % p,
                    first_day=first,
                    last_day=first + 6 + p,
                    yield_per_day=2 + ((y + p + seed) % 5),
                )
            )
    for i in range(SUBSCRIPTIONS):
        yard = "yard-%d" % ((i % yard_count) + seed)
        hive = Hive(
            hive_id="h%02d" % i,
            yard=yard,
            frames=6 + (i % 5),
            demand=3 + (i % 6),
        )
        hives.append(hive)
        subs.append(Subscription(subscriber="keeper-%02d" % (i % 5), hive_id=hive.hive_id))
    return Apiary(parcels, hives, subs)


def expected_shortfall(apiary, hive):
    days = []
    for day in range(HORIZON):
        total = 0
        for parcel in apiary.parcels:
            if parcel.yard != hive.yard:
                continue
            if parcel.first_day <= day <= parcel.last_day:
                total += parcel.yield_per_day
        if total < hive.demand:
            days.append(day)
    return tuple(days)


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def check_correctness():
    apiary = make_apiary(seed=0)
    try:
        notices = notices_mod.yard_notices(apiary)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "yard_notices raised %r" % (exc,))

    notices = list(notices)
    if len(notices) != len(apiary.subscriptions):
        fail("correctness", "expected %d notices, got %d" % (len(apiary.subscriptions), len(notices)))

    by_id = {hive.hive_id: hive for hive in apiary.hives}
    for notice, sub in zip(notices, apiary.subscriptions):
        if notice.subscriber != sub.subscriber or notice.hive_id != sub.hive_id:
            fail("correctness", "notice out of order: %r vs %r" % (notice, sub))
        hive = by_id[sub.hive_id]
        if notice.yard != hive.yard or notice.frames != hive.frames:
            fail("correctness", "notice lost hive details: %r" % (notice,))
        if not hasattr(notice, "shortfall_days"):
            fail("correctness", "notice has no shortfall_days field")
        got = tuple(notice.shortfall_days)
        want = expected_shortfall(apiary, hive)
        if got != want:
            fail(
                "correctness",
                "hive %s shortfall_days %r != %r" % (hive.hive_id, got, want),
            )

    empty = Apiary(apiary.parcels, apiary.hives, ())
    if len(list(notices_mod.yard_notices(empty))) != 0:
        fail("correctness", "no subscriptions should give no notices")


def count_bloom_builds():
    calls = []
    original = bloom_mod.build_bloom_map

    def counted(parcels):
        calls.append(1)
        return original(parcels)

    patched = []
    for name, module in list(sys.modules.items()):
        if not name.startswith("apiary"):
            continue
        if getattr(module, "build_bloom_map", None) is original:
            setattr(module, "build_bloom_map", counted)
            patched.append(module)
    try:
        notices_mod.yard_notices(make_apiary(seed=1))
    finally:
        for module in patched:
            setattr(module, "build_bloom_map", original)
    return len(calls)


def main():
    check_correctness()
    observed = count_bloom_builds()
    threshold = 3
    print("subscriptions: %d" % SUBSCRIPTIONS)
    print("bloom maps built: %d" % observed)
    print("threshold: <= %d" % threshold)
    if observed <= threshold:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
