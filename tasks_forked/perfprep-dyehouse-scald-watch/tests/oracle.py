"""Grade a scald_watch implementation."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 4


def fail(kind, msg=""):
    if msg:
        print(msg)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    from dyehouse import archive as archive_mod
    from dyehouse.archive import Recipe, UnknownShade
    from dyehouse.cards import LotCard
    from dyehouse.shed import open_shed
    from dyehouse import planner
except Exception:
    traceback.print_exc()
    fail("correctness", "package did not import")


def R(shade, bath_c, minutes):
    return Recipe(shade=shade, bath_c=bath_c, minutes=minutes,
                  dyes=(("indigo", 1.0),))


watch = getattr(planner, "scald_watch", None)
if not callable(watch):
    fail("correctness", "planner.scald_watch is missing or not callable")

# ---------------------------------------------------------------- functional
recipes = [
    R("AA-01", 60, 30),
    R("AA-02", 92, 40),
    R("AA-03", 105, 50),
    R("AA-04", 71, 20),
    R("AA-05", 92, 15),
]
cards = [
    LotCard("L3", "AA-03", 10.0, "mon"),
    LotCard("L1", "AA-01", 10.0, "mon"),
    LotCard("L2", "AA-02", 10.0, "mon"),
    LotCard("L5", "AA-05", 10.0, "mon"),
    LotCard("L4", "AA-04", 10.0, "tue"),
]

try:
    shed = open_shed(recipes, cards)
except Exception:
    traceback.print_exc()
    fail("correctness", "open_shed blew up")

try:
    got = watch(shed, "mon", 70)
except Exception:
    traceback.print_exc()
    fail("correctness", "scald_watch(mon, 70) raised")

want = [
    {"lot": "L3", "shade": "AA-03", "bath_c": 105, "over_by": 35},
    {"lot": "L2", "shade": "AA-02", "bath_c": 92, "over_by": 22},
    {"lot": "L5", "shade": "AA-05", "bath_c": 92, "over_by": 22},
]
if got != want:
    fail("correctness", "scald_watch(mon, 70) -> %r\nwanted %r" % (got, want))

if watch(shed, "mon", 200) != []:
    fail("correctness", "nothing is above a 200C ceiling")
if watch(shed, "sun", 10) != []:
    fail("correctness", "an unbooked day should give back an empty list")

got = watch(shed, "tue", 70)
want = [{"lot": "L4", "shade": "AA-04", "bath_c": 71, "over_by": 1}]
if got != want:
    fail("correctness", "scald_watch(tue, 70) -> %r\nwanted %r" % (got, want))

if watch(shed, "tue", 71) != []:
    fail("correctness", "the ceiling itself is not over the ceiling")

odd = open_shed(recipes, cards + [LotCard("L9", "ZZ-99", 1.0, "mon")])
try:
    watch(odd, "mon", 70)
except UnknownShade:
    pass
except Exception as exc:
    fail("correctness", "unknown shade raised %r, wanted UnknownShade" % (exc,))
else:
    fail("correctness", "an unwritten shade code should raise UnknownShade")

# --------------------------------------------------------------------- count
original = archive_mod.SwatchArchive.fetch_recipe
tally = {"n": 0}


def counted(self, shade):
    tally["n"] += 1
    return original(self, shade)


archive_mod.SwatchArchive.fetch_recipe = counted

CARD_COUNT = 40
big_recipes = [R("BB-%02d" % i, 40 + (i * 7) % 70, 20 + i) for i in range(CARD_COUNT)]
big_cards = [LotCard("K%02d" % i, "BB-%02d" % i, 5.0, "wed") for i in range(CARD_COUNT)]

try:
    big_shed = open_shed(big_recipes, big_cards)
except Exception:
    traceback.print_exc()
    fail("correctness", "open_shed blew up on the week book")

tally["n"] = 0
try:
    report = watch(big_shed, "wed", 65)
except Exception:
    traceback.print_exc()
    fail("correctness", "scald_watch raised on the week book")

observed = tally["n"]
archive_mod.SwatchArchive.fetch_recipe = original

expected = sorted(
    (
        {
            "lot": "K%02d" % i,
            "shade": "BB-%02d" % i,
            "bath_c": 40 + (i * 7) % 70,
            "over_by": 40 + (i * 7) % 70 - 65,
        }
        for i in range(CARD_COUNT)
        if 40 + (i * 7) % 70 > 65
    ),
    key=lambda row: (-row["over_by"], row["lot"]),
)
if report != expected:
    fail("correctness", "week-book report did not match")

print("cards on the day: %d" % CARD_COUNT)
print("archive shade reads during one scald_watch: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
