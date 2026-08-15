import unittest

from tapedeck.clip import Clip
from tapedeck.project import Session


class ProjectTest(unittest.TestCase):
    def test_place_and_length(self):
        session = Session(rate=8000)
        track = session.add_track("drums")
        track.place(100, Clip("hat", [0.1] * 50, 8000))
        track.place(0, Clip("kick", [0.9] * 80, 8000))
        self.assertEqual([offset for offset, _ in track.placements], [0, 100])
        self.assertEqual(track.end(), 150)
        self.assertEqual(session.length(), 150)

    def test_negative_offset(self):
        track = Session().add_track("bass")
        with self.assertRaises(ValueError):
            track.place(-1, Clip("note", [0.2], 44100))

    def test_empty_session(self):
        self.assertEqual(Session().length(), 0)


if __name__ == "__main__":
    unittest.main()
