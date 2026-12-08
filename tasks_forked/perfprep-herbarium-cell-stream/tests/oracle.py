"""Grading script. Run with python3 from the repo root."""

import os
import sys
import unittest

sys.path.insert(0, os.getcwd())

THRESHOLD = 5
SHEETS = 40
CAPTIONS = [
    "Acc. no",
    "Species",
    "Nat. Ord.",
    "Legit",
    "Coll. no",
    "Date",
    "Habitat & locality",
    "Elevation",
]


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def workload(schema_slots):
    cells = []
    for sheet in range(SHEETS):
        for position, caption in enumerate(CAPTIONS):
            cells.append((
                "S%04d" % sheet,
                caption,
                _text(caption, sheet, position),
            ))
    return cells


def _text(caption, sheet, position):
    if caption in ("Acc. no", "Coll. no", "Elevation"):
        return str(1000 + sheet * 7 + position)
    if caption == "Date":
        return "19%02d-0%d-1%d" % (60 + sheet % 39, 1 + sheet % 9, sheet % 10)
    return "%s %d" % (caption.split()[0], sheet)


# ---------------------------------------------------------------- correctness

try:
    from herbarium.errors import UnknownCaption
    from herbarium.templates import house_template
    import herbarium.transcribe as transcribe_mod
except Exception as exc:  # pragma: no cover
    fail("correctness", "the package does not import: %r" % (exc,))

stream_fn = getattr(transcribe_mod, "transcribe_stream", None)
if stream_fn is None:
    fail("correctness", "herbarium.transcribe.transcribe_stream is missing")

suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w")).run(suite)
if not result.wasSuccessful():
    fail("correctness", "the package's own tests no longer pass")

schema = house_template()
cells = [
    ("b", "Accession No.", "9"),
    ("a", "Determination", "Silene uniflora"),
    ("b", "Remarks", "sea cliff"),
    ("a", "Collected by", "R. Idle"),
    ("b", "Acc. no", "11"),
    ("a", "Det.", "K. Sands"),
    ("b", "Observations", "with thrift"),
    ("a", "Species", "Silene uniflora Roth"),
    ("b", "Date", "1988/04"),
]
pairs = stream_fn(schema, cells)
if [sheet_id for sheet_id, _ in pairs] != ["b", "a"]:
    fail("correctness", "sheets come back in the wrong order: %r" % (pairs,))
got = dict(pairs)
if got["b"]["accession"] != 11:
    fail("correctness", "a later cell must win: %r" % (got["b"]["accession"],))
if got["a"]["taxon"] != "Silene uniflora Roth":
    fail("correctness", "a later cell must win: %r" % (got["a"]["taxon"],))
if got["b"]["notes"] != ("sea cliff", "with thrift"):
    fail("correctness", "repeatable slots must accumulate: %r" % (got["b"]["notes"],))
if got["a"]["determiners"] != ("K. Sands",):
    fail("correctness", "repeatable slots must accumulate: %r" % (got["a"],))
if got["b"]["gathered_on"] != "1988-04":
    fail("correctness", "cells must be coerced: %r" % (got["b"]["gathered_on"],))
if got["a"]["collector"] != "R. Idle":
    fail("correctness", "plain slots must be filled: %r" % (got["a"],))
if got["a"]["family"] is not None or got["a"]["notes"] != ():
    fail("correctness", "untouched slots must stay empty: %r" % (got["a"],))
if len(stream_fn(schema, [])) != 0:
    fail("correctness", "an empty stream must give no records")
try:
    stream_fn(house_template(), [("a", "Colour of corolla", "pink")])
except UnknownCaption:
    pass
except Exception as exc:
    fail("correctness", "a stranger caption must raise UnknownCaption, got %r" % (exc,))
else:
    fail("correctness", "a stranger caption must raise UnknownCaption")

big = workload(None)
records = dict(stream_fn(house_template(), big))
if len(records) != SHEETS:
    fail("correctness", "expected %d sheets, got %d" % (SHEETS, len(records)))
if records["S0007"]["accession"] != 1049:
    fail("correctness", "wrong value read for sheet S0007")

# ------------------------------------------------------------------- counting

import herbarium.schema as schema_mod

calls = {"n": 0}
original = schema_mod.build_caption_index


def counted(slots):
    calls["n"] += 1
    return original(slots)


schema_mod.build_caption_index = counted
try:
    fresh = house_template()
    stream_fn(fresh, workload(None))
finally:
    schema_mod.build_caption_index = original

observed = calls["n"]
print("caption index builds: %d (threshold %d)" % (observed, THRESHOLD))
print("stream: %d sheets x %d cells" % (SHEETS, len(CAPTIONS)))
if observed <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)
print("FAIL(regressed)")
raise SystemExit(1)
