"""Grades a `blend_series` patch: correctness first, then vessel churn."""

import sys

THRESHOLD = 8
SERIES_LEN = 256


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


try:
    import dyehouse
    from dyehouse import blending, journal, vessels
    from dyehouse.recipes import from_card
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

series = getattr(blending, "blend_series", None)
if series is None or not callable(series):
    fail("correctness", "dyehouse.blending.blend_series is missing")

# ---------------------------------------------------------------- correctness
try:
    journal.clear()

    if list(series(from_card("rust"), [])) != []:
        fail("correctness", "an empty load list must give an empty card")

    for shade in ("rust", "moss", "slate", "plum"):
        recipe = from_card(shade)
        loads = [1.0, 0.25, 3.5, 0.0, 2.0, 1.0, 4.75]
        got = list(series(recipe, loads))
        if len(got) != len(loads):
            fail("correctness", "%s: got %d readings for %d loads"
                 % (shade, len(got), len(loads)))
        for load, reading in zip(loads, got):
            want = blending.preview_reading(recipe, load)
            if tuple(reading) != tuple(want):
                fail("correctness", "%s at load %r: %r != %r"
                     % (shade, load, tuple(reading), tuple(want)))

    if journal.LOT_JOURNAL:
        fail("correctness", "a gradient card must not add lots to the journal")

    # the rack has to come out of it usable
    recipe = from_card("moss")
    expected = blending.preview_reading(recipe, 1.0)
    if blending.blend_lot(recipe, 1.0) != expected:
        fail("correctness", "the rack was left dirty after a gradient card")
    if len(journal.LOT_JOURNAL) != 1:
        fail("correctness", "blend_lot stopped journalling")
    journal.clear()
except SystemExit:
    raise
except Exception as exc:  # noqa: BLE001
    fail("correctness", "blend_series raised: %r" % (exc,))

# ------------------------------------------------------------------- workload
calibrations = [0]
real_calibrate = vessels._calibrate


def counting_calibrate(channels):
    calibrations[0] += 1
    return real_calibrate(channels)


vessels._calibrate = counting_calibrate

loads = [0.5 + (i % 17) * 0.125 for i in range(SERIES_LEN)]
recipe = from_card("plum")

calibrations[0] = 0
try:
    card = list(series(recipe, loads))
finally:
    vessels._calibrate = real_calibrate

if len(card) != SERIES_LEN:
    fail("correctness", "the measured run gave %d readings for %d loads"
         % (len(card), SERIES_LEN))
if journal.LOT_JOURNAL:
    fail("correctness", "a gradient card must not add lots to the journal")

observed = calibrations[0]
print("loads in the card: %d" % SERIES_LEN)
print("baths brought up to trim: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
