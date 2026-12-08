SPEC = dict(
    slug="apiary-forage-outlook",
    language="Python",
    mechanism="index",
    category="apiary",
    tags=["apiary", "forage", "notices", "bloom", "subscriptions"],
    instruction="""## Forage outlook on yard notices

`yard_notices(apiary)` in `apiary/notices.py` builds one `Notice` per subscription,
in subscription order. Beekeepers have asked for the notice to say when their hive's
yard will not be carrying its weight.

Add a field `shortfall_days` to `Notice`, placed after `frames`:

- it is a tuple of day numbers, ascending, with no repeats;
- a day is in the tuple when the forage available in the notice's yard on that day is
  strictly less than the hive's `demand`;
- the days considered are exactly the days of the bloom horizon (`apiary.bloom.HORIZON`
  days, numbered from 0);
- a yard with no forage at all on a day counts as 0 forage on that day, so such a day is
  a shortfall day for any hive with a positive demand.

Every other field of `Notice`, and the order of the returned notices, stays as it is.
""",
    repo_files={
        "apiary/__init__.py": '''"""A small apiary management package.

Yards hold hives; parcels of forage bloom in the yards on their own schedule.
"""

from .model import Apiary, Hive, Parcel, Subscription, hive_for

__all__ = ["Apiary", "Hive", "Parcel", "Subscription", "hive_for"]
''',
        "apiary/model.py": '''"""Records kept about the apiary."""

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
''',
        "apiary/bloom.py": '''"""Forage available in each yard, day by day."""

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
''',
        "apiary/rotation.py": '''"""Deciding which yard a hive should stand in."""

from dataclasses import dataclass

from .bloom import bloom_map_for


@dataclass(frozen=True)
class Move:
    hive_id: str
    from_yard: str
    to_yard: str


def best_yard(bloom, yards):
    ranked = sorted(yards, key=lambda yard: (-bloom.season_total(yard), yard))
    return ranked[0] if ranked else None


def move_for_hive(bloom, hive, yards):
    target = best_yard(bloom, yards)
    if target is None or target == hive.yard:
        return None
    return Move(hive_id=hive.hive_id, from_yard=hive.yard, to_yard=target)


def plan_rotations(apiary):
    """Moves that would put every hive in the strongest yard of the season."""
    bloom = bloom_map_for(apiary)
    yards = apiary.yards()
    moves = []
    for hive in apiary.hives:
        move = move_for_hive(bloom, hive, yards)
        if move is not None:
            moves.append(move)
    return tuple(moves)
''',
        "apiary/harvest.py": '''"""Season forecasts for the hives."""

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
''',
        "apiary/notices.py": '''"""Notices sent to the beekeepers who watch a hive."""

from dataclasses import dataclass

from .model import hive_for


@dataclass(frozen=True)
class Notice:
    subscriber: str
    hive_id: str
    yard: str
    frames: int


def yard_notices(apiary):
    """One notice per subscription, in subscription order."""
    notices = []
    for sub in apiary.subscriptions:
        hive = hive_for(apiary, sub.hive_id)
        notices.append(
            Notice(
                subscriber=sub.subscriber,
                hive_id=hive.hive_id,
                yard=hive.yard,
                frames=hive.frames,
            )
        )
    return notices


def notices_for_subscriber(apiary, subscriber):
    return tuple(n for n in yard_notices(apiary) if n.subscriber == subscriber)
''',
        "apiary/sample.py": '''"""A small season used by the tests."""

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
''',
        "tests/__init__.py": "",
        "tests/test_bloom.py": '''import unittest

from apiary.bloom import HORIZON, bloom_map_for, build_bloom_map
from apiary.model import Parcel
from apiary.sample import build_sample_apiary


class BloomMapTest(unittest.TestCase):
    def test_forage_accumulates_across_overlapping_parcels(self):
        parcels = [
            Parcel("a", "north", "clover", 0, 2, 5),
            Parcel("b", "north", "borage", 1, 3, 2),
        ]
        bloom = build_bloom_map(parcels)
        self.assertEqual(bloom.forage("north", 0), 5)
        self.assertEqual(bloom.forage("north", 1), 7)
        self.assertEqual(bloom.forage("north", 3), 2)
        self.assertEqual(bloom.forage("north", 4), 0)

    def test_unknown_yard_has_no_forage(self):
        bloom = build_bloom_map([Parcel("a", "north", "clover", 0, 2, 5)])
        self.assertEqual(bloom.forage("south", 0), 0)

    def test_bloom_stops_at_the_horizon(self):
        bloom = build_bloom_map([Parcel("a", "north", "lime", 0, 500, 1)])
        self.assertEqual(len(list(bloom.days())), HORIZON)
        self.assertEqual(bloom.season_total("north"), HORIZON)

    def test_map_for_apiary_covers_every_yard(self):
        apiary = build_sample_apiary()
        bloom = bloom_map_for(apiary)
        self.assertEqual(bloom.yards(), apiary.yards())


if __name__ == "__main__":
    unittest.main()
''',
        "tests/test_rotation.py": '''import unittest

from apiary.bloom import bloom_map_for
from apiary.rotation import best_yard, plan_rotations
from apiary.sample import build_sample_apiary


class RotationTest(unittest.TestCase):
    def test_best_yard_is_the_richest_one(self):
        apiary = build_sample_apiary()
        bloom = bloom_map_for(apiary)
        target = best_yard(bloom, apiary.yards())
        totals = {yard: bloom.season_total(yard) for yard in apiary.yards()}
        self.assertEqual(totals[target], max(totals.values()))

    def test_no_hive_is_asked_to_stay_put(self):
        apiary = build_sample_apiary()
        for move in plan_rotations(apiary):
            self.assertNotEqual(move.from_yard, move.to_yard)

    def test_hives_already_in_the_best_yard_are_left_alone(self):
        apiary = build_sample_apiary()
        bloom = bloom_map_for(apiary)
        target = best_yard(bloom, apiary.yards())
        moved = {move.hive_id for move in plan_rotations(apiary)}
        for hive in apiary.hives_in(target):
            self.assertNotIn(hive.hive_id, moved)


if __name__ == "__main__":
    unittest.main()
''',
        "tests/test_harvest.py": '''import unittest

from apiary.bloom import build_bloom_map
from apiary.harvest import harvest_forecast, hive_surplus, strongest_hives
from apiary.model import Hive, Parcel
from apiary.sample import build_sample_apiary


class HarvestTest(unittest.TestCase):
    def test_surplus_ignores_days_below_demand(self):
        bloom = build_bloom_map([Parcel("a", "north", "clover", 0, 2, 10)])
        hive = Hive("h1", "north", 8, 4)
        self.assertEqual(hive_surplus(bloom, hive), 18)

    def test_forecast_covers_every_hive(self):
        apiary = build_sample_apiary()
        forecast = harvest_forecast(apiary)
        self.assertEqual(set(forecast), {hive.hive_id for hive in apiary.hives})

    def test_strongest_hives_are_ranked(self):
        apiary = build_sample_apiary()
        forecast = harvest_forecast(apiary)
        ranked = strongest_hives(apiary, limit=2)
        self.assertEqual(len(ranked), 2)
        self.assertGreaterEqual(forecast[ranked[0]], forecast[ranked[1]])


if __name__ == "__main__":
    unittest.main()
''',
        "tests/test_notices.py": '''import unittest

from apiary.notices import notices_for_subscriber, yard_notices
from apiary.sample import build_sample_apiary


class NoticesTest(unittest.TestCase):
    def test_one_notice_per_subscription_in_order(self):
        apiary = build_sample_apiary()
        notices = yard_notices(apiary)
        self.assertEqual(len(notices), len(apiary.subscriptions))
        for notice, sub in zip(notices, apiary.subscriptions):
            self.assertEqual(notice.subscriber, sub.subscriber)
            self.assertEqual(notice.hive_id, sub.hive_id)

    def test_notice_carries_the_hive_details(self):
        apiary = build_sample_apiary()
        by_id = {hive.hive_id: hive for hive in apiary.hives}
        for notice in yard_notices(apiary):
            hive = by_id[notice.hive_id]
            self.assertEqual(notice.yard, hive.yard)
            self.assertEqual(notice.frames, hive.frames)

    def test_filtering_by_subscriber(self):
        apiary = build_sample_apiary()
        picked = notices_for_subscriber(apiary, "keeper-0")
        self.assertTrue(picked)
        for notice in picked:
            self.assertEqual(notice.subscriber, "keeper-0")


if __name__ == "__main__":
    unittest.main()
''',
    },
    careful='''"""Efficient reference: the bloom map is made before the subscription loop."""

import pathlib

path = pathlib.Path("apiary/notices.py")
src = path.read_text()

src = src.replace(
    "from .model import hive_for",
    "from .bloom import bloom_map_for\\nfrom .model import hive_for",
)

src = src.replace(
    "    frames: int\\n",
    "    frames: int\\n    shortfall_days: tuple\\n",
)

src = src.replace(
    'def yard_notices(apiary):',
    "def _shortfall_days(bloom, hive):\\n"
    "    days = []\\n"
    "    for day in bloom.days():\\n"
    "        if bloom.forage(hive.yard, day) < hive.demand:\\n"
    "            days.append(day)\\n"
    "    return tuple(days)\\n"
    "\\n"
    "\\n"
    "def yard_notices(apiary):",
)

src = src.replace(
    "    notices = []\\n    for sub in apiary.subscriptions:",
    "    bloom = bloom_map_for(apiary)\\n    notices = []\\n    for sub in apiary.subscriptions:",
)

src = src.replace(
    "                frames=hive.frames,\\n",
    "                frames=hive.frames,\\n                shortfall_days=_shortfall_days(bloom, hive),\\n",
)

path.write_text(src)
print("careful applied")
''',
    naive='''"""Correct reference: each subscription asks the apiary for its bloom map."""

import pathlib

path = pathlib.Path("apiary/notices.py")
src = path.read_text()

src = src.replace(
    "from .model import hive_for",
    "from .bloom import bloom_map_for\\nfrom .model import hive_for",
)

src = src.replace(
    "    frames: int\\n",
    "    frames: int\\n    shortfall_days: tuple\\n",
)

src = src.replace(
    "        hive = hive_for(apiary, sub.hive_id)\\n",
    "        hive = hive_for(apiary, sub.hive_id)\\n        bloom = bloom_map_for(apiary)\\n",
)

src = src.replace(
    "                frames=hive.frames,\\n",
    "                frames=hive.frames,\\n"
    "                shortfall_days=tuple(\\n"
    "                    day\\n"
    "                    for day in bloom.days()\\n"
    "                    if bloom.forage(hive.yard, day) < hive.demand\\n"
    "                ),\\n",
)

path.write_text(src)
print("naive applied")
''',
    oracle='''"""Grades apiary/notices.py: correctness first, then bloom maps built."""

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
''',
)
