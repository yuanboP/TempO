import unittest

from stitchcraft.compiler import build_program, compile_source, parse_pattern
from stitchcraft.errors import PatternError

BASIC = """
# a small motif
thread crimson
run 10 0
satin 0 6
"""


class ParseTests(unittest.TestCase):
    def test_comments_and_blanks_are_ignored(self):
        self.assertEqual(parse_pattern("# hi\n\nrun 1 2\n"), [("run", 1, 2)])

    def test_unknown_directive(self):
        with self.assertRaises(PatternError):
            parse_pattern("wibble 1 2")

    def test_source_without_directives(self):
        with self.assertRaises(PatternError):
            parse_pattern("# nothing here\n")

    def test_non_numeric_offset(self):
        with self.assertRaises(PatternError):
            parse_pattern("run left right")

    def test_fill_step_must_be_positive(self):
        with self.assertRaises(PatternError):
            parse_pattern("fill 10 10 0")

    def test_source_must_be_text(self):
        with self.assertRaises(PatternError):
            parse_pattern(None)


class BuildTests(unittest.TestCase):
    def test_threads_are_grouped_in_first_use_order(self):
        program = compile_source("thread a\nrun 1 0\nthread b\nrun 1 0\n")
        self.assertEqual(program.threads, ("a", "b"))
        jumps = [s for s in program.stitches if s.kind == "jump"]
        self.assertEqual(len(jumps), 2)

    def test_repeat_expands_the_current_block(self):
        once = compile_source("thread a\nrun 1 0\n")
        many = compile_source("thread a\nrun 1 0\nrepeat 3 2 0\n")
        self.assertEqual(len(once.stitches), 2)
        self.assertEqual(len(many.stitches), 5)
        self.assertEqual(many.bounds, (1, 0, 7, 0))

    def test_fill_covers_the_grid(self):
        program = compile_source("thread a\nfill 4 4 2\n")
        fills = [s for s in program.stitches if s.kind == "fill"]
        self.assertEqual(len(fills), 9)

    def test_digest_depends_only_on_directives(self):
        self.assertEqual(compile_source(BASIC).digest, compile_source(BASIC).digest)
        self.assertNotEqual(
            compile_source(BASIC).digest,
            compile_source(BASIC + "run 1 1\n").digest,
        )

    def test_build_program_accepts_parsed_directives(self):
        directives = parse_pattern(BASIC)
        self.assertEqual(build_program(directives).digest, compile_source(BASIC).digest)

    def test_travel_is_non_negative(self):
        self.assertGreater(compile_source(BASIC).travel, 0)
