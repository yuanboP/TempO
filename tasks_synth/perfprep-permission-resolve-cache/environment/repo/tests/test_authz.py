
import unittest

from authz import RoleGraph, UnknownRole, permissions_of
from authz.audit import grants_directly, orphans, widest
from authz.sessions import Session


def build():
    g = RoleGraph()
    g.define("reader", ["read"])
    g.define("writer", ["write"], ["reader"])
    g.define("admin", ["delete"], ["writer"])
    return g


class TestRoles(unittest.TestCase):
    def test_direct(self):
        self.assertEqual(permissions_of(build(), "reader"), {"read"})

    def test_inherited(self):
        self.assertEqual(permissions_of(build(), "admin"), {"read", "write", "delete"})

    def test_unknown(self):
        with self.assertRaises(UnknownRole):
            permissions_of(build(), "nobody")

    def test_resolve_is_a_frozenset(self):
        self.assertIsInstance(build().resolve("admin"), frozenset)


class TestSession(unittest.TestCase):
    def test_may(self):
        session = Session(build(), "ada", ["writer"])
        self.assertTrue(session.may("read"))
        self.assertFalse(session.may("delete"))

    def test_permissions(self):
        self.assertEqual(Session(build(), "ada", ["admin"]).permissions(),
                         {"read", "write", "delete"})


class TestAudit(unittest.TestCase):
    def test_grants_directly(self):
        self.assertEqual(grants_directly(build(), "writer"), {"write"})

    def test_orphans(self):
        self.assertEqual(orphans(build()), ["admin"])

    def test_widest(self):
        self.assertEqual(widest(build()), "admin")


if __name__ == "__main__":
    unittest.main()
