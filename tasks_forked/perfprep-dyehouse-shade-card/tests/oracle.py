"""Grader for the shade-card feature."""

import os
import sys
import traceback

THRESHOLD = 4
PALETTE_SIZE = 48

PIGMENTS = (
    "azurite", "madder", "weld", "logwood",
    "cochineal", "indigo", "ochre", "gall", "saffron",
)


def fail(kind, message=""):
    if message:
        print(message)
    print("FAIL(%s)" % kind)
    sys.exit(0)


sys.path.insert(0, os.getcwd())

try:
    from tintworks import Recipe, VesselPool
    from tintworks import cards, mixing, vessels
except Exception:
    traceback.print_exc()
    fail("correctness", "package does not import")

shade_card = getattr(cards, "shade_card", None)
if not callable(shade_card):
    fail("correctness", "tintworks.cards.shade_card is missing")


def make_palette(count):
    palette = []
    for i in range(count):
        if i % 7 == 3:
            palette.append(Recipe("blank-%02d" % i, ()))
            continue
        parts = tuple(
            (PIGMENTS[(i + k) % len(PIGMENTS)], 1 + (i * (k + 2)) % 9)
            for k in range(1 + i % 4)
        )
        palette.append(Recipe("shade-%02d" % i, parts))
    return palette


def expected_for(palette, capacity_ml):
    return [
        (r.name, mixing.mix_sample(r, capacity_ml))
        for r in palette
        if r.parts
    ]


# ---------------------------------------------------------------- correctness
try:
    pool = VesselPool()
    palette = make_palette(23)
    snapshot = list(palette)
    want = expected_for(palette, pool.capacity_ml)

    got = shade_card(pool, palette)

    if not isinstance(got, list):
        fail("correctness", "shade_card returned %r, expected a list" % type(got))
    if len(got) != len(want):
        fail("correctness", "expected %d entries, got %d" % (len(want), len(got)))
    for index, (entry, (name, reading)) in enumerate(zip(got, want)):
        if getattr(entry, "name", None) != name:
            fail("correctness", "entry %d: name %r, expected %r"
                 % (index, getattr(entry, "name", None), name))
        if getattr(entry, "reading", None) != reading:
            fail("correctness", "entry %d (%s): reading %r, expected %r"
                 % (index, name, getattr(entry, "reading", None), reading))
        if tuple(entry) != (name, reading):
            fail("correctness", "entry %d is not a CardEntry pair" % index)

    if list(palette) != snapshot:
        fail("correctness", "shade_card modified the palette")

    if shade_card(pool, []) != []:
        fail("correctness", "an empty palette should give an empty card")

    if shade_card(VesselPool(), [Recipe("blank", ())]) != []:
        fail("correctness", "a recipe with no parts should not reach the card")

    again = shade_card(pool, palette)
    if [tuple(e) for e in again] != [tuple(e) for e in got]:
        fail("correctness", "a second call on the same pool disagreed with the first")

    wide = VesselPool(6000)
    wide_want = expected_for(palette, 6000)
    wide_got = [tuple(e) for e in shade_card(wide, palette)]
    if wide_got != wide_want:
        fail("correctness", "readings ignore the rack's capacity")
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    fail("correctness", "shade_card raised")

# ------------------------------------------------------------------- workload
tally = {"n": 0}
original = vessels.forge_vessel


def counted(*args, **kwargs):
    tally["n"] += 1
    return original(*args, **kwargs)


vessels.forge_vessel = counted
try:
    fresh_pool = VesselPool()
    big = make_palette(PALETTE_SIZE)
    result = shade_card(fresh_pool, big)
finally:
    vessels.forge_vessel = original

observed = tally["n"]
non_empty = len([r for r in big if r.parts])

if len(result) != non_empty:
    fail("correctness", "workload card had %d entries, expected %d"
         % (len(result), non_empty))

print("palette size: %d (%d with parts)" % (PALETTE_SIZE, non_empty))
print("vessels forged on first shade_card: %d (threshold: <= %d)"
      % (observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
