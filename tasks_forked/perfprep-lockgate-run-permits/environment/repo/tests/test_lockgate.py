
import unittest

from lockgate import Denied, Gate, UnknownStep
from lockgate.admissions import admit_all, turned_away
from lockgate.inspect import declares, describe, resolve
from lockgate.steps import register


register("signed_in", lambda r, s: r.get("user") is not None)
register("has_role", lambda r, s: r.get("role") in s.get("roles", ["admin"]))
register("fresh", lambda r, s: r.get("age", 0) <= s.get("max_age", 60))


def gate():
    return Gate("front", ["signed_in", ("has_role", {"roles": ["admin", "editor"]}),
                          lambda r, s: r.get("id") is not None])


def requests():
    return [{"id": 1, "user": "ada", "role": "admin", "age": 10},
            {"id": 2, "user": None, "role": "admin", "age": 10},
            {"id": 3, "user": "bo", "role": "guest", "age": 10}]


class TestSteps(unittest.TestCase):
    def test_name_step(self):
        self.assertEqual(resolve("signed_in").name, "signed_in")

    def test_pair_step(self):
        check = resolve(("has_role", {"roles": ["x"]}))
        self.assertEqual(check.settings["roles"], ["x"])

    def test_callable_step(self):
        self.assertTrue(resolve(lambda r, s: True).run({}))

    def test_unknown_step(self):
        with self.assertRaises(UnknownStep):
            resolve("nope")
        with self.assertRaises(UnknownStep):
            resolve(("a", "b", "c"))


class TestGate(unittest.TestCase):
    def test_admit(self):
        self.assertEqual(gate().admit(requests()[0])["id"], 1)

    def test_denied(self):
        with self.assertRaises(Denied):
            gate().admit(requests()[1])

    def test_names_and_len(self):
        self.assertEqual(gate().names()[:2], ["signed_in", "has_role"])
        self.assertEqual(len(gate()), 3)


class TestAdmissions(unittest.TestCase):
    def test_admit_all(self):
        self.assertEqual([r["id"] for r in admit_all(gate(), requests())], [1])

    def test_turned_away(self):
        self.assertEqual(turned_away(gate(), requests()),
                         [(2, "signed_in"), (3, "has_role")])


class TestInspect(unittest.TestCase):
    def test_describe(self):
        self.assertEqual(describe("signed_in"), "signed_in")
        self.assertTrue(describe(("fresh", {"max_age": 5})).startswith("fresh(max_age=5"))

    def test_declares(self):
        self.assertTrue(declares(("fresh", {"max_age": 5}), "max_age"))
        self.assertFalse(declares("fresh", "max_age"))


if __name__ == "__main__":
    unittest.main()
