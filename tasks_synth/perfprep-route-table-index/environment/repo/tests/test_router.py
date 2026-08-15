
import unittest

from router import Router, NoMatch
from router.admin import render, sections
from router.lint import duplicate_names, patterns_overlap, unnamed


def build():
    r = Router()
    r.add("home", "/")
    r.add("users", "/users")
    r.add("user", "/users/{id}")
    r.add("user_posts", "/users/{id}/posts")
    r.add("post", "/posts/{slug}")
    r.add("any_root", "/{anything}")
    return r


class TestDispatch(unittest.TestCase):
    def test_static(self):
        self.assertEqual(build().dispatch("/users"), ("users", {}))

    def test_parameter(self):
        self.assertEqual(build().dispatch("/users/7"), ("user", {"id": "7"}))

    def test_no_match(self):
        with self.assertRaises(NoMatch):
            build().dispatch("/users/7/posts/extra")


class TestAdmin(unittest.TestCase):
    def test_sections(self):
        labels = [section["label"] for section in sections(build())]
        self.assertEqual(labels, ["(parameter)", "(root)", "posts", "users"])

    def test_render(self):
        self.assertEqual(len(render(build()).split("\n")), 4)


class TestLint(unittest.TestCase):
    def test_overlap(self):
        r = build()
        users, user = r.routes[1], r.routes[2]
        self.assertFalse(patterns_overlap(users, user))
        self.assertTrue(patterns_overlap(r.routes[2], r.routes[2]))

    def test_wildcard_overlaps_a_literal(self):
        r = Router()
        a = r.add("a", "/users")
        b = r.add("b", "/{anything}")
        self.assertTrue(patterns_overlap(a, b))

    def test_unnamed_and_duplicates(self):
        r = build()
        r.add("", "/nameless")
        r.add("home", "/again")
        self.assertEqual(unnamed(r), ["/nameless"])
        self.assertEqual(duplicate_names(r), ["home"])


if __name__ == "__main__":
    unittest.main()
