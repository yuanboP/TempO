import sys

sys.path.insert(0, ".")

from apiary import Apiary, Hive, Journal, RegistryLink
import apiary.inspections as inspections
import apiary.registry as registry

THRESHOLD = 5


def fail(reason, detail):
    print("FAIL(%s): %s" % (reason, detail))
    raise SystemExit(1)


sweep = getattr(inspections, "record_requeening_sweep", None)
if sweep is None:
    fail("correctness", "apiary.inspections.record_requeening_sweep is missing")


def due(hive):
    return hive.queen_age_seasons >= 3 or hive.temperament == "hot"


def mixed_yard():
    yard = Apiary("mixed")
    yard.add(Hive("H-01", "river", queen_age_seasons=0))
    yard.add(Hive("H-02", "river", queen_age_seasons=3))
    yard.add(Hive("H-03", "ridge", temperament="hot"))
    yard.add(Hive("H-04", "ridge", queen_age_seasons=2))
    yard.add(Hive("H-05", "heath", queen_age_seasons=5, temperament="hot"))
    yard.add(Hive("H-06", "heath", queen_age_seasons=1, marked=False))
    yard.add(Hive("H-07", "river", queen_age_seasons=4, frames=6))
    yard.add(Hive("H-08", "ridge", queen_age_seasons=1, temperament="calm"))
    return yard


# ---- functional gate -------------------------------------------------------

yard = mixed_yard()
link = RegistryLink()
journal = Journal(link)
returned = sweep(journal, yard, "rae", "autumn", "winter queen")

expected = [hive.hive_id for hive in yard if due(hive)]
if returned != expected:
    fail("correctness", "returned %r, expected %r" % (returned, expected))

if len(journal.entries) != len(expected):
    fail(
        "correctness",
        "journal holds %d lines, expected %d" % (len(journal.entries), len(expected)),
    )

by_id = {hive.hive_id: hive for hive in yard}
for line, hive_id in zip(journal.entries, expected):
    hive = by_id[hive_id]
    if line["hive_id"] != hive_id:
        fail("correctness", "journal order is %r, expected %r" % (line["hive_id"], hive_id))
    if line["kind"] != "requeen":
        fail("correctness", "line kind is %r, expected 'requeen'" % (line["kind"],))
    if line["inspector"] != "rae" or line["season"] != "autumn":
        fail("correctness", "line carries %r / %r" % (line["inspector"], line["season"]))
    if line["note"] != "winter queen":
        fail("correctness", "line note is %r" % (line["note"],))
    if line["yard"] != hive.yard:
        fail("correctness", "line yard is %r, expected %r" % (line["yard"], hive.yard))

if journal.pending():
    fail("correctness", "%d lines left waiting in the journal" % len(journal.pending()))

if [line["hive_id"] for line in link.delivered] != expected:
    fail(
        "correctness",
        "registry holds %r, expected %r"
        % ([line["hive_id"] for line in link.delivered], expected),
    )

# nothing due
calm = [Hive("H-90", "calm"), Hive("H-91", "calm", queen_age_seasons=2)]
quiet_link = RegistryLink()
quiet_journal = Journal(quiet_link)
if sweep(quiet_journal, calm, "rae", "autumn") != []:
    fail("correctness", "a yard with nothing due should return []")
if quiet_journal.entries or quiet_link.delivered:
    fail("correctness", "a yard with nothing due should write nothing")

# plain list input, default note
plain = [Hive("H-70", "lane", queen_age_seasons=6), Hive("H-71", "lane")]
plain_link = RegistryLink()
plain_journal = Journal(plain_link)
if sweep(plain_journal, plain, "kit", "autumn") != ["H-70"]:
    fail("correctness", "a plain list of hives should work")
if plain_journal.entries[0]["note"] != "":
    fail("correctness", "the note should default to an empty string")

# ---- measurement -----------------------------------------------------------

original_submit = registry.RegistryLink.submit
tally = {"count": 0}


def counting_submit(self, entries):
    tally["count"] += 1
    return original_submit(self, entries)


registry.RegistryLink.submit = counting_submit

big = Apiary("big")
for number in range(48):
    big.add(Hive("B-%02d" % number, "big", queen_age_seasons=4))

work_link = RegistryLink()
work_journal = Journal(work_link)
tally["count"] = 0
written = sweep(work_journal, big, "rae", "autumn")

registry.RegistryLink.submit = original_submit

if len(written) != 48 or len(work_link.delivered) != 48:
    fail(
        "correctness",
        "sweep over 48 due hives wrote %d and delivered %d"
        % (len(written), len(work_link.delivered)),
    )

observed = tally["count"]
print("registry submissions for a 48 hive sweep: %d (threshold %d)" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
