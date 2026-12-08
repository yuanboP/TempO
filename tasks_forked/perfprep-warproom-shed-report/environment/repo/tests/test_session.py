import unittest

from warproom.session import LoomSession, open_session


class SessionTests(unittest.TestCase):
    def test_profile_for_returns_the_same_object(self):
        session = LoomSession()
        first = session.profile_for("delacroix-8")
        second = session.profile_for("delacroix-8")
        self.assertIs(first, second)

    def test_models_seen(self):
        session = LoomSession()
        session.profile_for("vosges-4")
        session.profile_for("delacroix-8")
        self.assertEqual(session.models_seen(), ("delacroix-8", "vosges-4"))

    def test_closed_session_refuses(self):
        with open_session() as session:
            session.profile_for("vosges-4")
        self.assertTrue(session.closed)
        with self.assertRaises(RuntimeError):
            session.profile_for("vosges-4")


if __name__ == "__main__":
    unittest.main()
