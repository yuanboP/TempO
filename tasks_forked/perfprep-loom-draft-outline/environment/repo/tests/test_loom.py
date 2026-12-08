import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loom import blocks, cards, drafts, layout, report, span


class SpanTest(unittest.TestCase):
    def test_motif_span_is_its_thread_count(self):
        self.assertEqual(span.measure(blocks.Motif("m", (1, 2, 3))), 3)

    def test_band_sums_its_parts(self):
        self.assertEqual(span.measure(drafts.plain().root), 6)

    def test_mirror_doubles(self):
        self.assertEqual(span.measure(drafts.twill().root), 28)

    def test_table_agrees_with_measure(self):
        root = drafts.medallion(3).root
        table = span.SpanTable(root)
        for block in blocks.walk(root):
            self.assertEqual(table.of(block), span.measure(block))

    def test_table_rejects_foreign_blocks(self):
        table = span.SpanTable(drafts.plain().root)
        with self.assertRaises(KeyError):
            table.of(blocks.Motif("stranger", (1,)))

    def test_fits(self):
        self.assertTrue(span.fits(8, 8))
        self.assertFalse(span.fits(9, 8))


class LayoutTest(unittest.TestCase):
    def test_plain_fits_one_pass(self):
        passes = layout.plan_passes(drafts.plain())
        self.assertEqual(len(passes), 1)
        self.assertEqual(passes[0].sections, ("motif:ground", "motif:pick"))
        self.assertEqual(passes[0].used, 6)

    def test_narrow_loom_splits(self):
        draft = drafts.twill()
        draft.width = 20
        passes = layout.plan_passes(draft)
        self.assertEqual([p.used for p in passes], [2, 24, 2])

    def test_idle_threads(self):
        self.assertEqual(layout.idle_threads(drafts.plain()), [2])

    def test_oversized_is_empty_on_a_wide_loom(self):
        self.assertEqual(layout.oversized(drafts.twill()), [])

    def test_oversized_reports_the_big_blocks(self):
        draft = drafts.twill()
        draft.width = 20
        self.assertEqual(draft.width, 20)
        self.assertIn("mirror", layout.oversized(draft))


class CardsTest(unittest.TestCase):
    def test_plain_columns(self):
        self.assertEqual(cards.columns(drafts.plain()), [0, 4])

    def test_twill_card_count(self):
        self.assertEqual(len(cards.punch(drafts.twill())), 8)

    def test_cards_cover_the_whole_span(self):
        draft = drafts.twill()
        punched = cards.punch(draft)
        last = punched[-1]
        self.assertEqual(last.column + last.width, span.measure(draft.root))


class ReportTest(unittest.TestCase):
    def test_summary(self):
        self.assertEqual(report.summary(drafts.plain()), "plain: 6 threads on 8, 2 motifs")

    def test_notes(self):
        self.assertEqual(report.notes(drafts.twill()), ["twill", "four shaft"])


if __name__ == "__main__":
    unittest.main()
