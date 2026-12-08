import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from assaylab import assay, certificate, intake, rig, specimens, worksheet


class SpecimenTests(unittest.TestCase):
    def test_rejects_unknown_matrix(self):
        with self.assertRaises(ValueError):
            specimens.Specimen("A-1", 10.0, "granite", 101)

    def test_rejects_zero_mass(self):
        with self.assertRaises(ValueError):
            specimens.Specimen("A-1", 0.0, "oxide", 101)

    def test_load_batch(self):
        batch = specimens.load_batch("LOT9", [("A-1", 11.0, "oxide", 101)])
        self.assertEqual(len(batch), 1)
        self.assertEqual(batch.tags(), ["A-1"])

    def test_synthetic_batch_is_deterministic(self):
        a = specimens.synthetic_batch("LOT1", 5)
        b = specimens.synthetic_batch("LOT1", 5)
        self.assertEqual(a.tags(), b.tags())


class RigTests(unittest.TestCase):
    def test_cold_rig_refuses_specimens(self):
        bench = rig.InstrumentRig()
        spec = specimens.Specimen("A-1", 11.0, "oxide", 101)
        self.assertFalse(bench.is_warm)
        with self.assertRaises(rig.RigNotWarm):
            bench.read(spec)

    def test_open_rig_yields_a_warm_rig(self):
        with rig.open_rig() as bench:
            self.assertTrue(bench.is_warm)
            self.assertEqual(bench.warmings, 1)

    def test_channels_persist_across_reads(self):
        batch = specimens.synthetic_batch("LOT2", 4)
        with rig.open_rig() as bench:
            for spec in batch:
                bench.read(spec)
            self.assertEqual(bench.channel_reads()["optical"], 4)
            self.assertEqual(bench.warmings, 1)

    def test_calibration_offsets(self):
        cal = rig.Calibration(lamp=1.0, balance=2.0, furnace=3.0)
        self.assertEqual(cal.offset_for("optical"), 1.0)
        self.assertEqual(cal.offset_for("thermal"), 3.0)

    def test_shutdown_cools_the_rig(self):
        bench = rig.InstrumentRig().warm()
        bench.shutdown()
        self.assertFalse(bench.is_warm)


class AssayTests(unittest.TestCase):
    def test_grade_is_weighted(self):
        readings = {"optical": 10.0, "gravimetric": 10.0, "thermal": 10.0}
        self.assertEqual(assay.grade_of(readings), 10.0)

    def test_record_shape(self):
        spec = specimens.Specimen("A-1", 11.0, "oxide", 101)
        with rig.open_rig() as bench:
            record = assay.certify_on(bench, spec)
        self.assertEqual(record["tag"], "A-1")
        self.assertEqual(record["matrix"], "oxide")
        self.assertIn("grade", record)
        self.assertEqual(set(record["readings"]), set(rig.CHANNELS))

    def test_spread_of_empty(self):
        self.assertEqual(assay.spread([]), 0.0)


class CertificateTests(unittest.TestCase):
    def test_single_specimen_matches_bench_read(self):
        spec = specimens.Specimen("A-1", 11.0, "oxide", 101)
        loose = certificate.certify_specimen(spec)
        with rig.open_rig() as bench:
            bench_record = assay.certify_on(bench, spec)
        self.assertEqual(loose, bench_record)

    def test_envelope_fields(self):
        batch = specimens.synthetic_batch("LOT3", 6)
        env = certificate.envelope(batch.lot, worksheet.run_worksheet(batch))
        self.assertEqual(env["lot"], "LOT3")
        self.assertEqual(env["count"], 6)
        self.assertEqual(len(env["specimens"]), 6)
        self.assertEqual(env["mean_grade"], certificate.mean_grade(env["specimens"]))
        self.assertEqual(env["flagged"], certificate.flagged_tags(env["specimens"]))

    def test_mean_of_empty(self):
        self.assertEqual(certificate.mean_grade([]), 0.0)


class WorksheetTests(unittest.TestCase):
    def test_run_worksheet_covers_every_specimen(self):
        batch = specimens.synthetic_batch("LOT4", 8)
        records = worksheet.run_worksheet(batch)
        self.assertEqual([r["tag"] for r in records], batch.tags())

    def test_recheck_only_returns_flagged(self):
        batch = specimens.synthetic_batch("LOT5", 8)
        records = worksheet.run_worksheet(batch)
        flagged = certificate.flagged_tags(records)
        still = worksheet.recheck_flagged(batch, batch.tags())
        self.assertEqual([r["tag"] for r in still], flagged)

    def test_duplicates_agree(self):
        batch = specimens.synthetic_batch("LOT6", 5)
        self.assertEqual(worksheet.duplicate_pairs(batch), [])

    def test_worksheet_envelope(self):
        batch = specimens.synthetic_batch("LOT7", 3)
        env = worksheet.worksheet_envelope(batch)
        self.assertEqual(env["count"], 3)


class IntakeTests(unittest.TestCase):
    def test_walk_in(self):
        record = intake.walk_in("W-1", 14.0, "sulphide", 210)
        self.assertEqual(record["tag"], "W-1")

    def test_counter_slip(self):
        record = intake.walk_in("W-2", 14.0, "sulphide", 211)
        slip = intake.counter_slip(record)
        self.assertTrue(slip.startswith("W-2 sulphide"))


if __name__ == "__main__":
    unittest.main()
