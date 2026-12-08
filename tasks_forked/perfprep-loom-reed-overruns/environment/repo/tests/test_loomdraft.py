import unittest

from loomdraft import (
    Block,
    Draft,
    SpanTable,
    compile_draft,
    count_blocks,
    heaviest_sections,
    measure_depth,
    measure_span,
    paths,
    plan_picks,
    section_lines,
    shaft_load,
)
from loomdraft.samples import plain_band, twill_sampler


class SpanTests(unittest.TestCase):
    def test_leaf_span_uses_repeat(self):
        self.assertEqual(measure_span(Block("a", threads=5, repeat=3)), 15)

    def test_branch_span_sums_children(self):
        root = Block(
            "r",
            threads=1,
            repeat=2,
            children=(Block("a", threads=4), Block("b", threads=5)),
        )
        self.assertEqual(measure_span(root), 20)

    def test_table_agrees_with_direct_measurement(self):
        root = twill_sampler().root
        table = SpanTable.build(root)
        for _, block in paths(root):
            self.assertEqual(table.of(block), measure_span(block))

    def test_table_covers_every_block(self):
        root = twill_sampler().root
        self.assertEqual(len(SpanTable.build(root)), count_blocks(root))


class GeometryTests(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(measure_depth(twill_sampler().root), 3)
        self.assertEqual(measure_depth(plain_band().root), 2)

    def test_paths_are_dotted(self):
        root = twill_sampler().root
        found = [path for path, _ in paths(root)]
        self.assertEqual(found[0], "sampler")
        self.assertIn("sampler.border.edge", found)


class PickTests(unittest.TestCase):
    def test_one_pick_per_leaf(self):
        root = twill_sampler().root
        table = SpanTable.build(root)
        picks = plan_picks(root, table)
        leaves = [b for _, b in paths(root) if b.is_leaf]
        self.assertEqual(len(picks), len(leaves))
        self.assertEqual(picks[0].path, "sampler.border.edge")

    def test_shaft_load_is_shared(self):
        root = plain_band().root
        load = shaft_load(root, SpanTable.build(root))
        self.assertEqual(load, {1: 20, 2: 20})


class ReportTests(unittest.TestCase):
    def test_sections_one_per_top_level_child(self):
        root = twill_sampler().root
        lines = section_lines(root, SpanTable.build(root))
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("border"))

    def test_heaviest_is_the_root(self):
        root = twill_sampler().root
        ranked = heaviest_sections(root, SpanTable.build(root))
        self.assertEqual(ranked[0], "sampler")


class CompileTests(unittest.TestCase):
    def test_plan_beam_matches_root_span(self):
        draft = twill_sampler()
        plan = compile_draft(draft, reed_width=100)
        self.assertEqual(plan.beam, measure_span(draft.root))
        self.assertEqual(plan.reed_width, 100)
        self.assertEqual(plan.title, "twill sampler")

    def test_plan_of_a_tiny_draft(self):
        plan = compile_draft(plain_band(), reed_width=64)
        self.assertEqual(plan.beam, 40)
        self.assertEqual(plan.depth, 2)
        self.assertEqual(len(plan.picks), 1)


class DraftTests(unittest.TestCase):
    def test_draft_repr(self):
        self.assertIn("plain band", repr(Draft("plain band", Block("band"))))


if __name__ == "__main__":
    unittest.main()
