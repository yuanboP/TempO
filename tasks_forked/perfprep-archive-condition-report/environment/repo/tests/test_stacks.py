import unittest

from stacks import (
    Catalog,
    CatalogError,
    MediaStore,
    ReelReader,
    Record,
    SpoolError,
    build_reel,
    digest_header,
    density_of,
    emulsion_of,
    emulsion_tally,
    faintest,
    mean_density,
    monthly_digest,
    open_spool,
    shelf_lines,
    shelf_report,
    transcribe,
)

EMULSIONS = ("silver", "diazo", "vesicular")
COLLECTIONS = ("atlas", "beacon", "coast")


def make_vault(reels=2, per_reel=4):
    media = MediaStore()
    records = []
    for r in range(reels):
        reel_id = "R-%02d" % (11 + r,)
        entries = []
        for i in range(per_reel):
            offset = 10 * (i + 1)
            ref = "%s-%02d" % (reel_id, i)
            entries.append(
                {
                    "offset": offset,
                    "density": round(0.30 + 0.07 * ((r * per_reel + i) % 10), 2),
                    "emulsion": EMULSIONS[(r + i) % 3],
                    "condition_note": "",
                }
            )
            records.append(
                Record(
                    ref=ref,
                    reel=reel_id,
                    offset=offset,
                    collection=COLLECTIONS[(r * per_reel + i) % 3],
                    accession="1998-%02d" % (1 + (i % 2),),
                )
            )
        media.add(build_reel(reel_id, entries))
    return Catalog(media, records)


class MediaTests(unittest.TestCase):
    def test_store_lists_reels(self):
        catalog = make_vault()
        self.assertEqual(catalog.media.reels(), ["R-11", "R-12"])

    def test_tampered_run_fails_the_header(self):
        catalog = make_vault(reels=1, per_reel=3)
        catalog.media.get("R-11")["entries"][0]["density"] = 0.99
        with self.assertRaises(SpoolError):
            open_spool("R-11", catalog.media)

    def test_unknown_reel(self):
        catalog = make_vault(reels=1)
        with self.assertRaises(SpoolError):
            open_spool("R-99", catalog.media)


class SpoolTests(unittest.TestCase):
    def test_frame_round_trip(self):
        catalog = make_vault(reels=1, per_reel=3)
        spool = open_spool("R-11", catalog.media)
        self.assertEqual(spool.offsets(), [10, 20, 30])
        frame = spool.frame(20)
        self.assertEqual(frame.reel, "R-11")
        self.assertEqual(frame.emulsion, "diazo")

    def test_missing_offset(self):
        catalog = make_vault(reels=1, per_reel=3)
        spool = open_spool("R-11", catalog.media)
        with self.assertRaises(SpoolError):
            spool.frame(999)


class CatalogTests(unittest.TestCase):
    def test_locate(self):
        catalog = make_vault()
        self.assertEqual(catalog.locate("R-12-01").reel, "R-12")
        self.assertEqual(catalog.locate("R-12-01").offset, 20)

    def test_unknown_reference(self):
        catalog = make_vault()
        self.assertIsNone(catalog.record("R-99-00"))
        with self.assertRaises(CatalogError):
            catalog.locate("R-99-00")

    def test_collections(self):
        catalog = make_vault()
        self.assertEqual(catalog.collections(), ["atlas", "beacon", "coast"])


class ReaderTests(unittest.TestCase):
    def test_reads_across_reels(self):
        catalog = make_vault()
        reader = ReelReader(catalog)
        self.assertEqual(reader.wound(), [])
        self.assertEqual(reader.read_frame("R-11-00").offset, 10)
        self.assertEqual(reader.read_frame("R-12-03").reel, "R-12")
        self.assertEqual(reader.wound(), ["R-11", "R-12"])


class AccessTests(unittest.TestCase):
    def test_transcribe(self):
        catalog = make_vault()
        self.assertEqual(transcribe("R-11-02", catalog).offset, 30)
        self.assertEqual(emulsion_of("R-11-02", catalog), "vesicular")
        self.assertAlmostEqual(density_of("R-11-00", catalog), 0.30)


class DigestTests(unittest.TestCase):
    def test_digest_lines(self):
        catalog = make_vault(reels=1, per_reel=4)
        text = monthly_digest(catalog, "1998-01")
        self.assertEqual(len(text.splitlines()), 2)
        self.assertTrue(text.startswith("R-11-00  atlas"))
        self.assertEqual(digest_header(catalog, "1998-01"), "accessions for 1998-01: 2 exposure(s)")

    def test_empty_month(self):
        catalog = make_vault()
        self.assertEqual(monthly_digest(catalog, "1970-01"), "")


class HoldingsTests(unittest.TestCase):
    def test_tally(self):
        catalog = make_vault()
        tally = emulsion_tally(catalog, "atlas")
        self.assertEqual(sum(tally.values()), len(catalog.refs_in("atlas")))

    def test_mean_and_faintest(self):
        catalog = make_vault()
        self.assertGreater(mean_density(catalog, "beacon"), 0.0)
        self.assertEqual(mean_density(catalog, "nowhere"), 0.0)
        self.assertIsNone(faintest(catalog, "nowhere"))
        self.assertEqual(faintest(catalog, "atlas"), "R-11-00")


class ShelfReportTests(unittest.TestCase):
    def test_shelf_report(self):
        catalog = make_vault()
        report = shelf_report(catalog, "atlas")
        self.assertEqual(report.total, len(catalog.refs_in("atlas")))
        self.assertEqual([row.reel for row in report.rows], ["R-11", "R-12"])
        self.assertIn("atlas (", shelf_lines(report))


if __name__ == "__main__":
    unittest.main()
