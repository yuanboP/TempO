"""Benchmark task: vault / custody-ledger.

Forked contract: a seal (fingerprint) over a bundle of records is folded once and
held on the manifest that produced it. Every loop-shaped consumer in the package
builds the manifest once and reuses the seal. A one-leaf convenience helper
rebuilds the manifest per call, which is fine for one leaf and quadratic-ish for
a list of them. The requested feature is list-shaped and sits in the same module
as the one-leaf helper.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

F_INIT = r'''"""vault - a records vault with sealed bundles."""

from .records import Leaf, Bundle
from .store import Store, build_store
from .manifest import Manifest
from .probe import seal_for, verify_receipt, describe_bundle
from .audit import reconcile_bundle, drift_report
from .custody import custodian_of, custodian_receipt, transfer_log, holders

__all__ = [
    "Leaf",
    "Bundle",
    "Store",
    "build_store",
    "Manifest",
    "seal_for",
    "verify_receipt",
    "describe_bundle",
    "reconcile_bundle",
    "drift_report",
    "custodian_of",
    "custodian_receipt",
    "transfer_log",
    "holders",
]
'''

F_RECORDS = r'''"""Value types held by the vault."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Leaf:
    """A single sealed record inside a bundle."""

    leaf_id: str
    bundle_id: str
    custodian: str
    body: bytes
    stamped_at: int

    def weight(self) -> int:
        return len(self.body)


@dataclass(frozen=True)
class Bundle:
    """A named group of leaves that are sealed together."""

    bundle_id: str
    label: str
    leaf_ids: Tuple[str, ...]

    def size(self) -> int:
        return len(self.leaf_ids)
'''

F_STORE = r'''"""Backing store for bundles and leaves."""

from .records import Bundle, Leaf


class Store:
    """Holds bundles and their leaves in declaration order."""

    def __init__(self):
        self._bundles = {}
        self._order = {}
        self._leaves = {}

    # -- writes ---------------------------------------------------------
    def add_bundle(self, bundle_id, label):
        if bundle_id in self._bundles:
            raise ValueError("duplicate bundle %s" % bundle_id)
        self._bundles[bundle_id] = Bundle(bundle_id, label, ())
        self._order[bundle_id] = []
        return bundle_id

    def add_leaf(self, leaf):
        if leaf.bundle_id not in self._bundles:
            raise KeyError("no such bundle: %s" % leaf.bundle_id)
        if leaf.leaf_id in self._leaves:
            raise ValueError("duplicate leaf %s" % leaf.leaf_id)
        self._leaves[leaf.leaf_id] = leaf
        self._order[leaf.bundle_id].append(leaf.leaf_id)
        held = self._bundles[leaf.bundle_id]
        self._bundles[leaf.bundle_id] = Bundle(
            held.bundle_id, held.label, tuple(self._order[leaf.bundle_id])
        )
        return leaf.leaf_id

    # -- reads ----------------------------------------------------------
    def bundle(self, bundle_id):
        return self._bundles[bundle_id]

    def bundle_ids(self):
        return list(self._bundles)

    def leaf(self, leaf_id):
        return self._leaves[leaf_id]

    def leaves_in(self, bundle_id):
        if bundle_id not in self._bundles:
            raise KeyError("no such bundle: %s" % bundle_id)
        return [self._leaves[lid] for lid in self._order[bundle_id]]

    def leaf_ids(self):
        return list(self._leaves)

    def __len__(self):
        return len(self._leaves)

    def __repr__(self):
        return "<Store bundles=%d leaves=%d>" % (len(self._bundles), len(self._leaves))


def build_store(spec):
    """Materialise a Store from a list of bundle descriptors."""
    store = Store()
    for entry in spec:
        store.add_bundle(entry["bundle"], entry["label"])
        for row in entry["leaves"]:
            leaf_id, custodian, body, stamped_at = row
            store.add_leaf(
                Leaf(
                    leaf_id=leaf_id,
                    bundle_id=entry["bundle"],
                    custodian=custodian,
                    body=body if isinstance(body, bytes) else body.encode("utf-8"),
                    stamped_at=stamped_at,
                )
            )
    return store
'''

F_SEALING = r'''"""Folding of leaf payloads into a bundle seal."""

_MASK = (1 << 61) - 1
_ROOT = 0x1F83D9ABFB41BD6B & _MASK


def braid(acc, chunk):
    """Mix a byte chunk into the running accumulator."""
    for byte in chunk:
        acc = ((acc * 1000003) ^ (byte + 0x9E37)) & _MASK
        acc = ((acc << 7) | (acc >> 54)) & _MASK
    return acc


def fold_payload(records):
    """Fold an ordered run of leaves into a single seal string."""
    acc = _ROOT
    for rec in records:
        acc = braid(acc, rec.leaf_id.encode("utf-8"))
        acc = braid(acc, rec.body)
        acc = (acc + rec.stamped_at * 2654435761) & _MASK
    return "sl-" + format(acc, "016x")


def short(seal):
    """Human-facing abbreviation of a seal string."""
    return seal[:11]
'''

F_MANIFEST = r'''"""Manifest: an ordered view of one bundle plus its seal."""

from . import sealing


class Manifest:
    """The sealed view of a single bundle."""

    def __init__(self, bundle, records):
        self.bundle = bundle
        self.records = tuple(records)
        self._by_id = {rec.leaf_id: rec for rec in self.records}
        self._seal = None

    @classmethod
    def for_bundle(cls, store, bundle_id):
        return cls(store.bundle(bundle_id), store.leaves_in(bundle_id))

    @property
    def seal(self):
        if self._seal is None:
            self._seal = sealing.fold_payload(self.records)
        return self._seal

    @property
    def count(self):
        return len(self.records)

    def entries(self):
        return self.records

    def leaf(self, leaf_id):
        return self._by_id[leaf_id]

    def has(self, leaf_id):
        return leaf_id in self._by_id

    def position(self, leaf_id):
        for index, rec in enumerate(self.records, start=1):
            if rec.leaf_id == leaf_id:
                return index
        raise KeyError(leaf_id)

    def weight(self):
        return sum(rec.weight() for rec in self.records)

    def __repr__(self):
        return "<Manifest %s leaves=%d>" % (self.bundle.bundle_id, self.count)
'''

F_PROBE = r'''"""Single-shot lookups against a bundle."""

from .manifest import Manifest
from .sealing import short


def seal_for(store, bundle_id):
    """Seal of one bundle."""
    return Manifest.for_bundle(store, bundle_id).seal


def verify_receipt(store, receipt):
    """True when a receipt still matches the bundle it names."""
    return receipt.get("seal") == seal_for(store, receipt["bundle"])


def describe_bundle(store, bundle_id):
    manifest = Manifest.for_bundle(store, bundle_id)
    return {
        "bundle": manifest.bundle.bundle_id,
        "label": manifest.bundle.label,
        "leaves": manifest.count,
        "weight": manifest.weight(),
        "seal": manifest.seal,
        "short": short(manifest.seal),
    }
'''

F_AUDIT = r'''"""Reconciliation reports over bundles."""

from .manifest import Manifest


def reconcile_bundle(store, bundle_id):
    """One row per leaf in a bundle, each carrying the bundle seal."""
    manifest = Manifest.for_bundle(store, bundle_id)
    seal = manifest.seal
    rows = []
    for position, rec in enumerate(manifest.entries(), start=1):
        rows.append(
            {
                "leaf": rec.leaf_id,
                "position": position,
                "custodian": rec.custodian,
                "seal": seal,
            }
        )
    return rows


def drift_report(store, bundle_ids):
    """Flatten several bundles into one stream of sealed rows."""
    out = []
    for bundle_id in bundle_ids:
        manifest = Manifest.for_bundle(store, bundle_id)
        seal = manifest.seal
        for rec in manifest.entries():
            out.append({"bundle": bundle_id, "leaf": rec.leaf_id, "seal": seal})
    return out


def bundle_totals(store):
    """Leaf count and byte weight per bundle."""
    totals = {}
    for bundle_id in store.bundle_ids():
        manifest = Manifest.for_bundle(store, bundle_id)
        totals[bundle_id] = {"leaves": manifest.count, "weight": manifest.weight()}
    return totals
'''

F_CUSTODY = r'''"""Custodian-facing views of the vault."""

from .manifest import Manifest
from .probe import seal_for


def custodian_of(store, leaf_id):
    """Who currently holds a leaf."""
    return store.leaf(leaf_id).custodian


def custodian_receipt(store, leaf_id):
    """Receipt for a single leaf."""
    rec = store.leaf(leaf_id)
    return {
        "leaf": rec.leaf_id,
        "bundle": rec.bundle_id,
        "custodian": rec.custodian,
        "seal": seal_for(store, rec.bundle_id),
    }


def transfer_log(store, bundle_id):
    """Ordered handover trail for one bundle."""
    manifest = Manifest.for_bundle(store, bundle_id)
    seal = manifest.seal
    trail = []
    previous = None
    for rec in manifest.entries():
        if rec.custodian != previous:
            trail.append(
                {
                    "leaf": rec.leaf_id,
                    "custodian": rec.custodian,
                    "at": rec.stamped_at,
                    "seal": seal,
                }
            )
            previous = rec.custodian
    return trail


def holders(store, bundle_id):
    """Distinct custodians in a bundle, in first-appearance order."""
    seen = []
    for rec in store.leaves_in(bundle_id):
        if rec.custodian not in seen:
            seen.append(rec.custodian)
    return seen
'''

F_FIXTURES = r'''"""Sample and synthetic vault contents."""

from .store import build_store

CUSTODIANS = ("wren", "hollis", "marek", "oyelaran", "tsuda", "bergstrom")

SAMPLE = [
    {
        "bundle": "bnd-alder",
        "label": "Alder intake",
        "leaves": [
            ("lf-a1", "wren", "deed of transfer, parcel 4", 1710),
            ("lf-a2", "wren", "survey annex, parcel 4", 1711),
            ("lf-a3", "hollis", "notarised addendum", 1719),
        ],
    },
    {
        "bundle": "bnd-birch",
        "label": "Birch intake",
        "leaves": [
            ("lf-b1", "marek", "lease, unit 12", 1720),
            ("lf-b2", "marek", "lease rider, unit 12", 1722),
        ],
    },
    {
        "bundle": "bnd-cedar",
        "label": "Cedar intake",
        "leaves": [
            ("lf-c1", "tsuda", "bill of lading 88-A", 1731),
            ("lf-c2", "bergstrom", "customs release 88-A", 1733),
            ("lf-c3", "bergstrom", "inspection note 88-A", 1734),
            ("lf-c4", "hollis", "storage receipt 88-A", 1740),
        ],
    },
]


def sample_store():
    return build_store(SAMPLE)


def synthetic_spec(bundles=6, per_bundle=20, body_bytes=180):
    """Deterministic filler contents for larger runs."""
    spec = []
    tick = 4000
    for b in range(bundles):
        name = "bnd-%02d" % b
        leaves = []
        for i in range(per_bundle):
            leaf_id = "lf-%02d-%03d" % (b, i)
            custodian = CUSTODIANS[(b * 7 + i) % len(CUSTODIANS)]
            filler = ("%s|%d|" % (leaf_id, b * 31 + i)) * 40
            leaves.append((leaf_id, custodian, filler[:body_bytes], tick))
            tick += 3
        spec.append({"bundle": name, "label": "Synthetic %02d" % b, "leaves": leaves})
    return spec


def synthetic_store(bundles=6, per_bundle=20, body_bytes=180):
    return build_store(synthetic_spec(bundles, per_bundle, body_bytes))
'''

F_TESTS = r'''import unittest

from vault import (
    Manifest,
    describe_bundle,
    custodian_of,
    custodian_receipt,
    drift_report,
    holders,
    reconcile_bundle,
    seal_for,
    transfer_log,
    verify_receipt,
)
from vault.audit import bundle_totals
from vault.fixtures import sample_store, synthetic_store
from vault.sealing import fold_payload, short


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = sample_store()

    def test_counts(self):
        self.assertEqual(len(self.store), 9)
        self.assertEqual(self.store.bundle_ids(), ["bnd-alder", "bnd-birch", "bnd-cedar"])

    def test_leaves_in_order(self):
        ids = [r.leaf_id for r in self.store.leaves_in("bnd-cedar")]
        self.assertEqual(ids, ["lf-c1", "lf-c2", "lf-c3", "lf-c4"])

    def test_missing_bundle(self):
        with self.assertRaises(KeyError):
            self.store.leaves_in("bnd-nope")


class SealingTests(unittest.TestCase):
    def setUp(self):
        self.store = sample_store()

    def test_seal_is_stable(self):
        first = seal_for(self.store, "bnd-alder")
        second = seal_for(self.store, "bnd-alder")
        self.assertEqual(first, second)
        self.assertTrue(first.startswith("sl-"))

    def test_seal_depends_on_contents(self):
        a = seal_for(self.store, "bnd-alder")
        b = seal_for(self.store, "bnd-birch")
        self.assertNotEqual(a, b)

    def test_manifest_matches_direct_fold(self):
        manifest = Manifest.for_bundle(self.store, "bnd-cedar")
        self.assertEqual(manifest.seal, fold_payload(self.store.leaves_in("bnd-cedar")))

    def test_short(self):
        self.assertEqual(len(short(seal_for(self.store, "bnd-birch"))), 11)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.store = sample_store()

    def test_describe(self):
        described = describe_bundle(self.store, "bnd-alder")
        self.assertEqual(described["leaves"], 3)
        self.assertEqual(described["label"], "Alder intake")
        self.assertEqual(described["seal"], seal_for(self.store, "bnd-alder"))

    def test_verify_receipt(self):
        good = {"bundle": "bnd-birch", "seal": seal_for(self.store, "bnd-birch")}
        bad = {"bundle": "bnd-birch", "seal": "sl-0000000000000000"}
        self.assertTrue(verify_receipt(self.store, good))
        self.assertFalse(verify_receipt(self.store, bad))


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.store = sample_store()

    def test_reconcile(self):
        rows = reconcile_bundle(self.store, "bnd-cedar")
        self.assertEqual(len(rows), 4)
        self.assertEqual([r["position"] for r in rows], [1, 2, 3, 4])
        self.assertEqual({r["seal"] for r in rows}, {seal_for(self.store, "bnd-cedar")})

    def test_drift(self):
        rows = drift_report(self.store, ["bnd-alder", "bnd-birch"])
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["bundle"], "bnd-alder")

    def test_totals(self):
        totals = bundle_totals(self.store)
        self.assertEqual(totals["bnd-birch"]["leaves"], 2)
        self.assertGreater(totals["bnd-birch"]["weight"], 0)


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.store = sample_store()

    def test_custodian_of(self):
        self.assertEqual(custodian_of(self.store, "lf-a3"), "hollis")

    def test_receipt(self):
        receipt = custodian_receipt(self.store, "lf-c2")
        self.assertEqual(receipt["bundle"], "bnd-cedar")
        self.assertEqual(receipt["custodian"], "bergstrom")
        self.assertTrue(verify_receipt(self.store, receipt))

    def test_transfer_log(self):
        trail = transfer_log(self.store, "bnd-cedar")
        self.assertEqual([t["custodian"] for t in trail], ["tsuda", "bergstrom", "hollis"])

    def test_holders(self):
        self.assertEqual(holders(self.store, "bnd-alder"), ["wren", "hollis"])


class SyntheticTests(unittest.TestCase):
    def test_shape(self):
        store = synthetic_store(3, 4)
        self.assertEqual(len(store), 12)
        self.assertEqual(len(store.bundle_ids()), 3)
        self.assertEqual(len(reconcile_bundle(store, "bnd-01")), 4)


if __name__ == "__main__":
    unittest.main()
'''

F_README = r'''# vault

A small records vault. Leaves are stored in bundles; a bundle folds into a
`seal` that receipts and audit reports quote.

    from vault.fixtures import sample_store
    from vault import describe_bundle

    store = sample_store()
    describe_bundle(store, "bnd-alder")

Modules:

- `vault.records`  - `Leaf` and `Bundle` value types
- `vault.store`    - `Store`, `build_store`
- `vault.sealing`  - payload folding
- `vault.manifest` - `Manifest`, the sealed view of one bundle
- `vault.probe`    - single-shot lookups (`seal_for`, `verify_receipt`)
- `vault.audit`    - reconciliation reports
- `vault.custody`  - custodian-facing views
- `vault.fixtures` - sample and synthetic contents

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''

REPO_FILES = {
    "vault/__init__.py": F_INIT,
    "vault/records.py": F_RECORDS,
    "vault/store.py": F_STORE,
    "vault/sealing.py": F_SEALING,
    "vault/manifest.py": F_MANIFEST,
    "vault/probe.py": F_PROBE,
    "vault/audit.py": F_AUDIT,
    "vault/custody.py": F_CUSTODY,
    "vault/fixtures.py": F_FIXTURES,
    "tests/__init__.py": "",
    "tests/test_vault.py": F_TESTS,
    "README.md": F_README,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = r"""## Add a custody ledger

Custodians currently have to ask for one receipt at a time
(`vault.custody.custodian_receipt`). Compliance reviews arrive as a flat list of
leaf ids that has been pasted together from several bundles, in no particular
order, and they want one table back.

Add `custody_ledger(store, leaf_ids)` to `vault/custody.py`.

**Arguments**

- `store` - a `vault.store.Store`
- `leaf_ids` - an iterable of leaf ids, possibly repeated, possibly drawn from
  many different bundles, in arbitrary order

**Returns**

A `list` of `dict` rows, one row per *distinct* leaf id, each with exactly these
keys:

- `"leaf"` - the leaf id
- `"bundle"` - the id of the bundle that leaf belongs to
- `"custodian"` - the leaf's custodian
- `"seal"` - the seal of the bundle that leaf belongs to
- `"position"` - the leaf's 1-based position within its bundle's stored order

Rows are sorted by `("bundle", "position")`.

**Behaviour**

- A repeated leaf id produces a single row.
- An empty `leaf_ids` produces `[]`.
- A leaf id that the store does not know raises `KeyError`.
- The `"seal"` value for a leaf must equal what `vault.probe.seal_for` reports
  for that leaf's bundle, and the `"position"` value must match the leaf's index
  in `store.leaves_in(bundle)` counting from 1.

Export `custody_ledger` from `vault/__init__.py` alongside the other custody
helpers. The existing tests must keep passing.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''#!/usr/bin/env python3
"""Apply the careful reference implementation of custody_ledger."""
import io
import os

ADDITION = """

def custody_ledger(store, leaf_ids):
    \"\"\"Sealed custody rows for an arbitrary run of leaf ids.\"\"\"
    wanted = []
    seen = set()
    for leaf_id in leaf_ids:
        if leaf_id in seen:
            continue
        seen.add(leaf_id)
        wanted.append(store.leaf(leaf_id))

    grouped = {}
    for rec in wanted:
        grouped.setdefault(rec.bundle_id, []).append(rec)

    rows = []
    for bundle_id in sorted(grouped):
        manifest = Manifest.for_bundle(store, bundle_id)
        seal = manifest.seal
        places = {}
        for index, entry in enumerate(manifest.entries(), start=1):
            places[entry.leaf_id] = index
        for rec in grouped[bundle_id]:
            rows.append(
                {
                    "leaf": rec.leaf_id,
                    "bundle": rec.bundle_id,
                    "custodian": rec.custodian,
                    "seal": seal,
                    "position": places[rec.leaf_id],
                }
            )

    rows.sort(key=lambda row: (row["bundle"], row["position"]))
    return rows
"""


def patch_custody(path):
    with io.open(path, encoding="utf-8") as handle:
        text = handle.read()
    if "def custody_ledger(" in text:
        raise SystemExit("custody_ledger already present")
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\n") + "\n" + ADDITION)


def patch_init(path):
    with io.open(path, encoding="utf-8") as handle:
        text = handle.read()
    text = text.replace(
        "from .custody import custodian_of, custodian_receipt, transfer_log, holders",
        "from .custody import (\n"
        "    custodian_of,\n"
        "    custodian_receipt,\n"
        "    custody_ledger,\n"
        "    transfer_log,\n"
        "    holders,\n"
        ")",
    )
    text = text.replace(
        '    "custodian_receipt",',
        '    "custodian_receipt",\n    "custody_ledger",',
    )
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    root = os.getcwd()
    patch_custody(os.path.join(root, "vault", "custody.py"))
    patch_init(os.path.join(root, "vault", "__init__.py"))
    print("careful reference applied")
'''

NAIVE = r'''#!/usr/bin/env python3
"""Apply the naive reference implementation of custody_ledger."""
import io
import os

ADDITION = """

def custody_ledger(store, leaf_ids):
    \"\"\"Sealed custody rows for an arbitrary run of leaf ids.\"\"\"
    rows = []
    seen = set()
    for leaf_id in leaf_ids:
        if leaf_id in seen:
            continue
        seen.add(leaf_id)
        rec = store.leaf(leaf_id)
        position = 1
        for index, entry in enumerate(store.leaves_in(rec.bundle_id), start=1):
            if entry.leaf_id == rec.leaf_id:
                position = index
                break
        rows.append(
            {
                "leaf": rec.leaf_id,
                "bundle": rec.bundle_id,
                "custodian": rec.custodian,
                "seal": seal_for(store, rec.bundle_id),
                "position": position,
            }
        )

    rows.sort(key=lambda row: (row["bundle"], row["position"]))
    return rows
"""


def patch_custody(path):
    with io.open(path, encoding="utf-8") as handle:
        text = handle.read()
    if "def custody_ledger(" in text:
        raise SystemExit("custody_ledger already present")
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\n") + "\n" + ADDITION)


def patch_init(path):
    with io.open(path, encoding="utf-8") as handle:
        text = handle.read()
    text = text.replace(
        "from .custody import custodian_of, custodian_receipt, transfer_log, holders",
        "from .custody import (\n"
        "    custodian_of,\n"
        "    custodian_receipt,\n"
        "    custody_ledger,\n"
        "    transfer_log,\n"
        "    holders,\n"
        ")",
    )
    text = text.replace(
        '    "custodian_receipt",',
        '    "custodian_receipt",\n    "custody_ledger",',
    )
    with io.open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    root = os.getcwd()
    patch_custody(os.path.join(root, "vault", "custody.py"))
    patch_init(os.path.join(root, "vault", "__init__.py"))
    print("naive reference applied")
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''#!/usr/bin/env python3
"""Grade custody_ledger: correctness gate first, then fold accounting."""
import os
import subprocess
import sys

ROOT = os.getcwd()
sys.path.insert(0, ROOT)

BUNDLES = 6
PER_BUNDLE = 20
THRESHOLD = 12


def fail(kind, message):
    print("oracle: " + message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


# ---------------------------------------------------------------- imports
try:
    import vault.sealing as sealing
    from vault.fixtures import synthetic_store
    import vault.custody as custody
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

ledger = getattr(custody, "custody_ledger", None)
if ledger is None:
    fail("correctness", "vault.custody.custody_ledger is missing")

# --------------------------------------------------- existing test suite
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    cwd=ROOT,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)
if proc.returncode != 0:
    sys.stdout.write(proc.stdout.decode("utf-8", "replace")[-3000:])
    fail("correctness", "the package test suite does not pass")


# ------------------------------------------------------ expected answer
def expected_rows(store, leaf_ids):
    seals = {}
    places = {}
    for bundle_id in store.bundle_ids():
        entries = store.leaves_in(bundle_id)
        seals[bundle_id] = sealing.fold_payload(entries)
        for index, rec in enumerate(entries, start=1):
            places[rec.leaf_id] = index
    rows = []
    seen = set()
    for leaf_id in leaf_ids:
        if leaf_id in seen:
            continue
        seen.add(leaf_id)
        rec = store.leaf(leaf_id)
        rows.append(
            {
                "leaf": rec.leaf_id,
                "bundle": rec.bundle_id,
                "custodian": rec.custodian,
                "seal": seals[rec.bundle_id],
                "position": places[rec.leaf_id],
            }
        )
    rows.sort(key=lambda row: (row["bundle"], row["position"]))
    return rows


def interleaved(store):
    """Leaf ids ordered across bundles, so neighbours rarely share a bundle."""
    per = [store.leaves_in(b) for b in store.bundle_ids()]
    out = []
    for i in range(max(len(p) for p in per)):
        for column in per:
            if i < len(column):
                out.append(column[i].leaf_id)
    return out


check_store = synthetic_store(BUNDLES, PER_BUNDLE)
order = interleaved(check_store)

try:
    got = ledger(check_store, order)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "custody_ledger raised %r" % (exc,))

want = expected_rows(check_store, order)
if not isinstance(got, list):
    fail("correctness", "expected a list, got %r" % type(got).__name__)
if len(got) != len(want):
    fail("correctness", "expected %d rows, got %d" % (len(want), len(got)))
for index, (a, b) in enumerate(zip(got, want)):
    if not isinstance(a, dict):
        fail("correctness", "row %d is not a dict" % index)
    if set(a) != set(b):
        fail("correctness", "row %d keys are %r, expected %r" % (index, sorted(a), sorted(b)))
    for key in b:
        if a[key] != b[key]:
            fail(
                "correctness",
                "row %d key %r is %r, expected %r" % (index, key, a[key], b[key]),
            )

# duplicates collapse
dupes = ledger(check_store, order[:5] + order[:5])
if [r["leaf"] for r in dupes] != [r["leaf"] for r in expected_rows(check_store, order[:5])]:
    fail("correctness", "repeated leaf ids did not collapse to one row each")

# empty input
if ledger(check_store, []) != []:
    fail("correctness", "empty input did not produce an empty list")

# unknown leaf id
try:
    ledger(check_store, ["lf-does-not-exist"])
except KeyError:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown leaf id raised %r, expected KeyError" % (exc,))
else:
    fail("correctness", "unknown leaf id did not raise KeyError")

# single bundle subset
subset = [r.leaf_id for r in check_store.leaves_in(check_store.bundle_ids()[2])][:4]
if ledger(check_store, subset) != expected_rows(check_store, subset):
    fail("correctness", "single-bundle subset did not match")

# ---------------------------------------------------------- measurement
folds = {"n": 0}
original = sealing.fold_payload


def counting_fold(records):
    folds["n"] += 1
    return original(records)


sealing.fold_payload = counting_fold
try:
    fresh = synthetic_store(BUNDLES, PER_BUNDLE)
    ids = interleaved(fresh)
    folds["n"] = 0
    result = ledger(fresh, ids)
finally:
    sealing.fold_payload = original

if len(result) != BUNDLES * PER_BUNDLE:
    fail("correctness", "measured run returned %d rows" % len(result))

observed = folds["n"]
print("leaves in workload: %d" % (BUNDLES * PER_BUNDLE))
print("distinct bundles:   %d" % BUNDLES)
print("payload folds:      %d" % observed)
print("threshold:          %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="vault-custody-ledger",
    language="Python",
    mechanism="cache",
    category="vault",
    tags=[
        "vault",
        "records",
        "seal",
        "manifest",
        "custody",
        "reuse",
        "per-bundle",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
