
import unittest

from bibfmt import Authority, Session, UnknownKey
from bibfmt.inline import lookup, render, render_one
from bibfmt.references import authors_in, build


def authority():
    return Authority({
        "knuth74": {"title": "Structured Programming", "authors": ["Donald Knuth"], "year": 1974},
        "dijkstra68": {"title": "Go To Considered Harmful", "authors": ["Edsger Dijkstra"], "year": 1968},
    })


class TestAuthority(unittest.TestCase):
    def test_ask(self):
        self.assertEqual(authority().ask("knuth74")["year"], 1974)

    def test_unknown(self):
        with self.assertRaises(UnknownKey):
            authority().ask("nope")


class TestSession(unittest.TestCase):
    def test_resolve_holds_the_answer(self):
        s = Session(authority())
        s.resolve("knuth74")
        self.assertEqual(s.known(), ["knuth74"])

    def test_resolve_is_stable(self):
        s = Session(authority())
        self.assertEqual(s.resolve("knuth74"), s.resolve("knuth74"))

    def test_absent_stays_absent(self):
        s = Session(authority())
        for _ in range(3):
            with self.assertRaises(UnknownKey):
                s.resolve("ghost")


class TestReferences(unittest.TestCase):
    def test_build(self):
        out = build(authority(), ["knuth74", "ghost", "dijkstra68"])
        self.assertEqual([k for k, _ in out], ["knuth74", "dijkstra68"])

    def test_authors_in(self):
        self.assertEqual(authors_in(authority(), ["knuth74"]), ["Donald Knuth"])


class TestInline(unittest.TestCase):
    def test_lookup(self):
        self.assertEqual(lookup(authority(), "dijkstra68")["year"], 1968)

    def test_render(self):
        self.assertEqual(render("k", {"authors": ["Donald Knuth"], "year": 1974}),
                         "(Knuth 1974)")

    def test_render_one(self):
        self.assertEqual(render_one(authority(), "knuth74"), "(Knuth 1974)")


if __name__ == "__main__":
    unittest.main()
