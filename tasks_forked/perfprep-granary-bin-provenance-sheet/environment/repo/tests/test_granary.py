import unittest

from granary import Lot, Store
from granary import intake, manifest, provenance, transfer
from granary.seal import fold_seal, seal_of_bin


def sample_store():
    store = Store()
    store.open_bin("B-11", "north", grade="milling")
    store.open_bin("B-12", "north", grade="feed")
    store.open_bin("B-20", "south", grade="milling")
    intake.tip(store, "B-11", "L-1", "Haverly", 132, 8200)
    intake.tip(store, "B-11", "L-2", "Osk", 128, 7400)
    intake.tip(store, "B-11", "L-3", "Haverly", 141, 9100)
    intake.tip(store, "B-12", "L-4", "Redmill", 155, 6300)
    intake.tip(store, "B-20", "L-5", "Osk", 119, 10400)
    return store


class SealTests(unittest.TestCase):
    def test_seal_depends_on_order(self):
        a = Lot("L-1", "Haverly", 132, 8200)
        b = Lot("L-2", "Osk", 128, 7400)
        self.assertNotEqual(fold_seal([a, b]), fold_seal([b, a]))

    def test_empty_bin_has_a_seal(self):
        store = Store()
        store.open_bin("B-99", "west")
        self.assertEqual(len(store.seals.seal_for("B-99")), 20)

    def test_cache_follows_deposits(self):
        store = sample_store()
        before = store.seals.seal_for("B-11")
        intake.tip(store, "B-11", "L-9", "Osk", 130, 500)
        after = store.seals.seal_for("B-11")
        self.assertNotEqual(before, after)
        self.assertEqual(after, seal_of_bin(store.bin("B-11")))

    def test_cache_follows_withdrawals(self):
        store = sample_store()
        before = store.seals.seal_for("B-11")
        store.withdraw("B-11", "L-2")
        self.assertNotEqual(before, store.seals.seal_for("B-11"))


class ManifestTests(unittest.TestCase):
    def test_bin_manifest(self):
        store = sample_store()
        row = manifest.bin_manifest(store, "B-11")
        self.assertEqual(row["lots"], 3)
        self.assertEqual(row["kilos"], 24700)
        self.assertEqual(row["silo"], "north")
        self.assertEqual(row["seal"], seal_of_bin(store.bin("B-11")))

    def test_silo_manifest(self):
        store = sample_store()
        rows = manifest.silo_manifest(store, "north")
        self.assertEqual([r["bin"] for r in rows], ["B-11", "B-12"])

    def test_grade_summary(self):
        store = sample_store()
        rows = manifest.grade_summary(store, "milling")
        self.assertEqual([r["bin"] for r in rows], ["B-11", "B-20"])


class TransferTests(unittest.TestCase):
    def test_receipt(self):
        store = sample_store()
        row = transfer.transfer_receipt(store, "B-20", "Wexler")
        self.assertEqual(row["kilos"], 10400)
        self.assertEqual(row["hauler"], "Wexler")

    def test_release_note(self):
        store = sample_store()
        rows = transfer.release_note(store, ["B-11", "B-12"], "Wexler")
        self.assertEqual(len(rows), 2)

    def test_accept_transfer_rejects_wrong_seal(self):
        store = sample_store()
        self.assertTrue(
            transfer.accept_transfer(store, "B-11", store.seals.seal_for("B-11"))
        )
        with self.assertRaises(transfer.SealMismatch):
            transfer.accept_transfer(store, "B-11", "0" * 20)


class ProvenanceTests(unittest.TestCase):
    def test_lot_stamp(self):
        store = sample_store()
        stamp = provenance.find_lot(store, "B-11", "L-2")
        self.assertEqual(stamp["grower"], "Osk")
        self.assertEqual(stamp["silo"], "north")
        self.assertEqual(stamp["kilos"], 7400)
        self.assertEqual(stamp["seal"], seal_of_bin(store.bin("B-11")))

    def test_missing_lot(self):
        store = sample_store()
        self.assertIsNone(provenance.find_lot(store, "B-11", "L-77"))

    def test_trace_lot(self):
        store = sample_store()
        self.assertEqual(provenance.trace_lot(store, "L-5")["bin"], "B-20")
        self.assertIsNone(provenance.trace_lot(store, "L-77"))

    def test_unknown_bin(self):
        store = sample_store()
        with self.assertRaises(KeyError):
            provenance.find_lot(store, "B-00", "L-1")


class IntakeTests(unittest.TestCase):
    def test_day_book(self):
        store = sample_store()
        lots = [Lot("L-6", "Osk", 120, 100), Lot("L-7", "Osk", 121, 200)]
        ticket = intake.day_book(store, "B-12", lots)
        self.assertEqual(ticket["lot"], "L-7")
        self.assertEqual(ticket["seal"], seal_of_bin(store.bin("B-12")))


if __name__ == "__main__":
    unittest.main()
