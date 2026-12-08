"""Grade a candidate `draft_manifest` in the vaultworks repository.

Run with python3 from the repository root.
"""

import subprocess
import sys

THRESHOLD = 8

FUNCTIONAL = r"""
import sys

import vaultworks
from vaultworks import catalog
from vaultworks import drafting
from vaultworks.readers import ShelfFault

FIELDS = ["condition", "leaves", "ref", "shelf", "title"]


def check(condition, message):
    if not condition:
        print("functional failure: " + message)
        sys.exit(1)


check(hasattr(drafting, "draft_manifest"), "drafting.draft_manifest is missing")

box = catalog.box("T-14")
manifest = drafting.draft_manifest(box)

check(isinstance(manifest, list), "manifest is not a list")
check(
    len(manifest) == len(box.refs),
    "manifest has %d entries for %d references" % (len(manifest), len(box.refs)),
)
check(
    [entry["ref"] for entry in manifest] == list(box.refs),
    "manifest is not in box order",
)
for entry, ref in zip(manifest, box.refs):
    seated = catalog.folio(ref)
    check(sorted(entry) == FIELDS, "entry %s has fields %s" % (ref, sorted(entry)))
    check(entry["shelf"] == seated.shelf, "entry %s has the wrong shelf" % ref)
    check(entry["title"] == seated.title, "entry %s has the wrong title" % ref)
    check(entry["leaves"] == seated.leaves, "entry %s has the wrong leaf count" % ref)
    check(
        entry["condition"] == seated.condition, "entry %s has the wrong condition" % ref
    )

small = catalog.box("R-03")
check(
    drafting.draft_manifest(small) == [drafting.describe_folio(r) for r in small.refs],
    "manifest disagrees with describe_folio",
)

repeated = catalog.Box(code="X-01", refs=("NA-001", "NA-001", "SC-002"))
check(
    [e["ref"] for e in drafting.draft_manifest(repeated)]
    == ["NA-001", "NA-001", "SC-002"],
    "repeated references are not repeated in the manifest",
)

check(drafting.draft_manifest(catalog.Box(code="X-02", refs=())) == [], "empty box")

try:
    drafting.draft_manifest(catalog.Box(code="X-03", refs=("ZZ-999",)))
except (catalog.UnknownFolio, ShelfFault, KeyError):
    pass
else:
    print("functional failure: an unseated reference was invented")
    sys.exit(1)

# the paperwork that was already there still drafts the same way
note = drafting.draft_transfer_note(box)
check(note["folios"] == len(box.refs), "transfer note regressed")
check(
    note["leaves"] == sum(catalog.folio(r).leaves for r in box.refs),
    "transfer note leaf total regressed",
)
report = drafting.draft_condition_report(box)
check(
    {row["ref"] for row in report["flagged"]}
    == {r for r in box.refs if catalog.folio(r).condition != "sound"},
    "condition report regressed",
)
seats = drafting.draft_seat_list(catalog.box("R-03"))
check(list(seats) == sorted(seats), "seat list regressed")

print("functional ok")
"""

COUNT = r"""
import vaultworks
from vaultworks import catalog
from vaultworks import drafting
from vaultworks import readers

mounts = []
original = readers.mount_reader


def counted(shelf):
    mounts.append(shelf)
    return original(shelf)


readers.mount_reader = counted

# first use of the workload, on a cold interpreter
drafting.draft_manifest(catalog.box("T-14"))

readers.mount_reader = original
print("MOUNTS=%d" % len(mounts))
"""


def run(source):
    return subprocess.run(
        [sys.executable, "-c", source],
        capture_output=True,
        text=True,
    )


def main():
    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if suite.returncode != 0:
        sys.stdout.write(suite.stdout)
        sys.stderr.write(suite.stderr)
        print("FAIL(correctness)")
        return 1

    functional = run(FUNCTIONAL)
    if functional.returncode != 0 or "functional ok" not in functional.stdout:
        sys.stdout.write(functional.stdout)
        sys.stderr.write(functional.stderr)
        print("FAIL(correctness)")
        return 1

    counted = run(COUNT)
    if counted.returncode != 0:
        sys.stdout.write(counted.stdout)
        sys.stderr.write(counted.stderr)
        print("FAIL(correctness)")
        return 1

    marker = [
        line for line in counted.stdout.splitlines() if line.startswith("MOUNTS=")
    ]
    if not marker:
        sys.stdout.write(counted.stdout)
        print("FAIL(correctness)")
        return 1

    observed = int(marker[-1].split("=", 1)[1])
    print("readers mounted on first draft_manifest: %d" % observed)
    print("threshold: %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
