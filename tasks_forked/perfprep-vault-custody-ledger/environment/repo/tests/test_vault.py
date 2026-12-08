import unittest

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
