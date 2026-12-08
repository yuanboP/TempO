import unittest

from ropewalk.book import LayBook
from ropewalk.coils import Coil
from ropewalk.garnish import Garnish
from ropewalk.lay import compile_lay, strike
from ropewalk.specs import LaySpec
from ropewalk.walk import preview_lay, register_lay, run_walk, ticket_lay
from ropewalk.yarns import catalogue


def _spec():
    return LaySpec(
        catalogue("manila"),
        strands=3,
        twist_dir="S",
        twist_per_metre=40.0,
        garnish=(Garnish("whipping", 0.1),),
    )


class WalkOpsTests(unittest.TestCase):
    def test_preview_matches_plan(self):
        spec = _spec()
        preview = preview_lay(spec)
        plan = compile_lay(spec)
        self.assertEqual(preview["mark"], plan.lay_mark)
        self.assertEqual(preview["strands"], 3)
        self.assertEqual(preview["knots"], 32)
        self.assertIn("whipping", preview["garnish"])

    def test_ticket_mentions_mark(self):
        spec = _spec()
        ticket = ticket_lay(spec)
        plan = compile_lay(spec)
        self.assertIn(plan.lay_mark, ticket)
        self.assertIn("3S", ticket)
        self.assertIn("whipping", ticket)

    def test_register_appends(self):
        spec = _spec()
        book = LayBook()
        register_lay(spec, book)
        register_lay(spec, book)
        self.assertEqual(len(book), 2)
        self.assertEqual(book.marks()[0], compile_lay(spec).lay_mark)

    def test_run_walk_matches_strike(self):
        spec = _spec()
        coil = Coil(tag="N17", length_m=18.5, core_id="core-a")
        struck = run_walk(spec, coil)
        direct = strike(compile_lay(spec), coil)
        self.assertEqual(struck, direct)
        self.assertEqual(struck.tag, "N17")
        self.assertEqual(struck.length_m, 18.5)

    def test_run_walk_does_not_bind_original(self):
        spec = _spec()
        run_walk(spec, Coil(tag="X", length_m=9.0))
        self.assertIsNone(spec.bound_length)

    def test_preview_and_ticket_agree_on_mark(self):
        spec = _spec()
        preview = preview_lay(spec)
        ticket = ticket_lay(spec)
        self.assertIn(preview["mark"], ticket)


if __name__ == "__main__":
    unittest.main()
