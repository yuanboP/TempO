"""Grade pigment/intake.py:collision_report."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pigment.swatch import make_swatch
from pigment import normalize as normalize_module

BASE = (12.0, 30.0, 44.0, 18.0, 9.0, 51.0, 27.0, 33.0, 6.0, 40.0, 22.0, 15.0)
OTHER = (60.0, 4.0, 11.0, 47.0, 38.0, 2.0, 19.0, 9.0, 55.0, 13.0, 31.0, 26.0)
THIRD = (3.0, 7.0, 61.0, 5.0, 24.0, 12.0, 44.0, 2.0, 17.0, 8.0, 36.0, 50.0)


def scaled(bands, factor):
    return tuple(reading * factor for reading in bands)


def fail(reason, detail):
    print("detail: " + detail)
    print("FAIL(" + reason + ")")
    sys.exit(1)


try:
    from pigment.intake import collision_report
except Exception as error:
    fail("correctness", "collision_report is not importable from pigment.intake: %r" % (error,))


def check(label, book, batch, expected):
    try:
        observed = collision_report(book, batch)
    except Exception as error:
        fail("correctness", "%s raised %r" % (label, error))
    if list(observed) != expected:
        fail("correctness", "%s gave %r, expected %r" % (label, observed, expected))


book = [
    make_swatch("K1", "ochre", BASE, gloss=22),
    make_swatch("K2", "ochre twin", scaled(BASE, 2.0), gloss=26),
    make_swatch("K3", "slate", OTHER, gloss=48),
    make_swatch("K4", "gorse", THIRD, gloss=4),
]
batch = [
    make_swatch("N1", "slate matte", OTHER, gloss=12),
    make_swatch("N2", "ochre dim", scaled(BASE, 0.5), gloss=20),
    make_swatch("N3", "gorse bright", scaled(THIRD, 4.0), gloss=8),
    make_swatch("N4", "ochre wash", scaled(BASE, 8.0), gloss=29),
    make_swatch("N5", "slate deep", scaled(OTHER, 0.25), gloss=44),
]

check("empty book", [], batch, [])
check("empty batch", book, [], [])
check("no collisions", [book[2]], [batch[1]], [])
check(
    "mixed batch",
    book,
    batch,
    [("N2", "K1"), ("N3", "K4"), ("N4", "K1"), ("N5", "K3")],
)
check("single pair", [book[1]], [batch[1]], [("N2", "K2")])

original = normalize_module.spectral_signature
counter = {"calls": 0}


def counted(swatch):
    counter["calls"] += 1
    return original(swatch)


for module_name in list(sys.modules):
    if module_name == "pigment" or module_name.startswith("pigment."):
        module = sys.modules[module_name]
        for attribute, value in list(vars(module).items()):
            if value is original:
                setattr(module, attribute, counted)

BOOK_SIZE = 180
BATCH_SIZE = 180
COLLIDERS = 12


def spread(seed):
    return tuple(1.0 + ((seed * (index + 3) * 37) % 97) for index in range(12))


load_book = [make_swatch("BK%03d" % index, "book %d" % index, spread(index + 1), gloss=20)
             for index in range(BOOK_SIZE)]
load_batch = []
for index in range(BATCH_SIZE):
    if index % (BATCH_SIZE // COLLIDERS) == 0:
        twin = load_book[BOOK_SIZE - 1 - (index % 7)]
        load_batch.append(make_swatch("BT%03d" % index, "twin %d" % index,
                                      scaled(twin.bands, 2.0), gloss=twin.gloss + 3))
    else:
        load_batch.append(make_swatch("BT%03d" % index, "batch %d" % index,
                                      spread(index + 5000), gloss=20))

result = collision_report(load_book, load_batch)
observed = counter["calls"]

for module_name in list(sys.modules):
    if module_name == "pigment" or module_name.startswith("pigment."):
        module = sys.modules[module_name]
        for attribute, value in list(vars(module).items()):
            if value is counted:
                setattr(module, attribute, original)

if len(result) < COLLIDERS:
    fail("correctness", "workload expected at least %d collisions, got %d" % (COLLIDERS, len(result)))

threshold = 3 * (BOOK_SIZE + BATCH_SIZE)
print("signature evaluations: %d" % observed)
print("threshold: %d" % threshold)

if observed <= threshold:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
