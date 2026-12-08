"""Grader: run from the repository root with python3."""

import subprocess
import sys

THRESHOLD = 4
FLEET = 40


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


# ---- functional gate -----------------------------------------------------

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", "existing tests fail:\n" + proc.stdout + proc.stderr)

try:
    from apiary import filing, registry
    from apiary.model import Relocation
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(filing, "file_relocations"):
    fail("correctness", "apiary.filing.file_relocations is missing")


def moves(count, start=1, prefix="M"):
    return [
        Relocation(
            "%s-%d" % (prefix, n),
            "H-%03d" % n,
            "Y-1",
            "Y-2",
            "2025-06-%02d" % (1 + (n % 28)),
        )
        for n in range(start, start + count)
    ]


seen = []
real_submit_batch = registry.RegistryGateway.submit_batch


def spy(self, records):
    records = list(records)
    seen.append(records)
    return real_submit_batch(self, records)


registry.RegistryGateway.submit_batch = spy

gateway = registry.RegistryGateway(registry.Transport())

# 1. plain lodgement
batch = moves(6)
lodged = filing.file_relocations(gateway, batch)
if not isinstance(lodged, dict):
    fail("correctness", "expected a dict, got %r" % (type(lodged),))
expected = {"M-%d" % n: "RCP-REL-M-%d" % n for n in range(1, 7)}
if lodged != expected:
    fail("correctness", "wrong result mapping: %r" % (lodged,))
if list(lodged) != ["M-%d" % n for n in range(1, 7)]:
    fail("correctness", "result is not in lodgement order: %r" % (list(lodged),))
for move in batch:
    if move.receipt != "RCP-REL-%s" % move.ref:
        fail("correctness", "%s carries receipt %r" % (move.ref, move.receipt))

order = [record["ref"] for records in seen for record in records]
if order != ["M-%d" % n for n in range(1, 7)]:
    fail("correctness", "relocations reached the registry out of order: %r" % (order,))
kinds = {record["kind"] for records in seen for record in records}
if kinds != {"relocation"}:
    fail("correctness", "unexpected record kinds: %r" % (kinds,))

# 2. already lodged relocations are left alone
del seen[:]
mixed = moves(4, start=20)
mixed[1].receipt = "RCP-REL-OLD"
mixed[3].receipt = "RCP-REL-OLDER"
again = filing.file_relocations(gateway, mixed)
if set(again) != {"M-20", "M-22"}:
    fail("correctness", "re-lodged something already on the register: %r" % (set(again),))
if mixed[1].receipt != "RCP-REL-OLD" or mixed[3].receipt != "RCP-REL-OLDER":
    fail("correctness", "an existing receipt was overwritten")
resent = [record["ref"] for records in seen for record in records]
if sorted(resent) != ["M-20", "M-22"]:
    fail("correctness", "wrong records sent: %r" % (resent,))

# 3. nothing to do
del seen[:]
done = moves(3, start=50)
for move in done:
    move.receipt = "RCP-REL-DONE"
if filing.file_relocations(gateway, done) != {}:
    fail("correctness", "expected an empty dict when there is nothing to lodge")

# 4. the manifest still reads correctly
from apiary.manifest import render_manifest

if "RCP-REL-M-1" not in render_manifest(batch[0]):
    fail("correctness", "manifest does not show the lodged reference")

# ---- measurement ---------------------------------------------------------

trips = []
registry.RegistryGateway.submit_batch = real_submit_batch


def counter(self, records):
    records = list(records)
    if records:
        trips.append(len(records))
    return real_submit_batch(self, records)


registry.RegistryGateway.submit_batch = counter

fresh_gateway = registry.RegistryGateway(registry.Transport())
filing.file_relocations(fresh_gateway, moves(FLEET, start=100, prefix="W"))

registry.RegistryGateway.submit_batch = real_submit_batch

observed = len(trips)
print("relocations lodged: %d" % FLEET)
print("registry lodgements: %d" % observed)
print("threshold: <= %d" % THRESHOLD)

if sum(trips) != FLEET:
    fail("correctness", "%d records reached the registry, expected %d" % (sum(trips), FLEET))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
