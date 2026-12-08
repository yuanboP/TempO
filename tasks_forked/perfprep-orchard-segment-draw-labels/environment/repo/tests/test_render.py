import unittest

from orchard import plan as plan_mod
from orchard import render

from .fixtures import small_block


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.plan = plan_mod.build_plan(self.root, 20.0)
        self.lines = render.render_plan(self.plan)

    def test_one_line_per_segment(self):
        self.assertEqual(len(self.lines), len(list(self.root.walk())))

    def test_lines_follow_the_walk_order(self):
        for line, node in zip(self.lines, self.root.walk()):
            self.assertIn(node.kind + " " + node.key, line)

    def test_indentation_tracks_depth(self):
        for line, node in zip(self.lines, self.root.walk()):
            depth = node.key.count(".")
            self.assertTrue(line.startswith("  " * depth + node.kind))

    def test_tail_reports_the_pulse_count(self):
        for line, segment in zip(self.lines, plan_mod.segments(self.plan)):
            tail = (
                "staged x%d" % segment.stages if segment.stages > 1 else "single"
            )
            self.assertTrue(line.endswith(tail), line)

    def test_render_text_joins_the_lines(self):
        self.assertEqual(render.render_text(self.plan), "\n".join(self.lines))


if __name__ == "__main__":
    unittest.main()
