"""Grading script for the intake reconciliation feature.

Run with python3 from the repository root.
"""

import sys

sys.path.insert(0, ".")

import herbarium.intake as intake
import herbarium.traits as traits
from herbarium.model import Sheet


def bail(kind, message):
    print("oracle: " + message)
    print("FAIL(" + kind + ")")
    raise SystemExit(1)


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


# ---------------------------------------------------------------- functional

reconcile = getattr(intake, "reconcile", None)
if not callable(reconcile):
    bail("correctness", "herbarium.intake.reconcile is missing")

shelved = [
    sheet("A1", "Carex nigra", ["glaucous", "caespitose"]),
    sheet("A2", "Salix alba", ["downy"]),
    sheet("A3", "carex  NIGRA", ["Tufted", "glaucescent"]),
]
arriving = [
    sheet("B1", "CAREX nigra", ["tufted", "glaucous"]),
    sheet("B2", "Betula pendula", ["weeping"]),
    sheet("B3", "betula   PENDULA", ["pendulous"]),
    sheet("B4", "Salix alba", ["pubescent"]),
]

shelved_copy = list(shelved)
arriving_copy = list(arriving)

report = reconcile(shelved, arriving)

if not hasattr(report, "duplicates") or not hasattr(report, "accepted"):
    bail("correctness", "reconcile did not return an object with .duplicates and .accepted")

duplicates = list(report.duplicates)
accepted = list(report.accepted)

if [s.accession for s, _ in duplicates] != ["B1", "B4"]:
    bail("correctness", "wrong duplicate sheets: %r" % ([s.accession for s, _ in duplicates],))
if [a for _, a in duplicates] != ["A1", "A2"]:
    bail("correctness", "wrong matched accessions: %r" % ([a for _, a in duplicates],))
if [s.accession for s in accepted] != ["B2", "B3"]:
    bail("correctness", "wrong accepted sheets: %r" % ([s.accession for s in accepted],))
if shelved != shelved_copy or arriving != arriving_copy:
    bail("correctness", "reconcile modified one of its inputs")

empty = reconcile([], [])
if list(empty.duplicates) or list(empty.accepted):
    bail("correctness", "reconcile([], []) should report nothing")
only_new = reconcile([], arriving)
if [s.accession for s in only_new.accepted] != ["B1", "B2", "B3", "B4"]:
    bail("correctness", "with nothing shelved every arriving sheet is accepted")
if list(only_new.duplicates):
    bail("correctness", "with nothing shelved nothing is a duplicate")
nothing_arriving = reconcile(shelved, [])
if list(nothing_arriving.accepted) or list(nothing_arriving.duplicates):
    bail("correctness", "an empty arriving batch reports nothing")

# ------------------------------------------------------------------ workload


def batch(prefix, count, offset):
    out = []
    for i in range(count):
        index = i + offset
        out.append(
            sheet(
                "%s%04d" % (prefix, i),
                "Genus%03d species%04d" % (index % 89, index),
                (
                    "trait%03d" % (index % 17),
                    "trait%03d" % (index % 31),
                    "hairy" if index % 2 else "glabrous",
                ),
            )
        )
    return out


SHELF_SIZE = 300
BATCH_SIZE = 300

big_shelved = batch("H", SHELF_SIZE, 0)
big_arriving = batch("N", BATCH_SIZE, 100000)
for slot, source in ((11, 7), (150, 220), (287, 41)):
    big_arriving[slot] = big_shelved[source].with_traits(
        tuple(reversed(big_shelved[source].traits))
    )

expansions = [0]
original_expand = traits.expand


def counted_expand(tokens):
    expansions[0] += 1
    return original_expand(tokens)


traits.expand = counted_expand
try:
    big_report = reconcile(big_shelved, big_arriving)
finally:
    traits.expand = original_expand

observed = expansions[0]
limit = 4 * (SHELF_SIZE + BATCH_SIZE)

if len(list(big_report.duplicates)) != 3 or len(list(big_report.accepted)) != BATCH_SIZE - 3:
    bail(
        "correctness",
        "workload reconciled wrongly: %d duplicates, %d accepted"
        % (len(list(big_report.duplicates)), len(list(big_report.accepted))),
    )

print("trait expansions on first reconcile: %d (limit %d)" % (observed, limit))

if observed <= limit:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
