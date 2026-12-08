import unittest

from apiary.link import DictTransport, GaugeRequest, LinkSession, UnknownHive, decode_frame, encode_frame
from apiary.model import Reading


class FrameTest(unittest.TestCase):
    def test_encode_round_trips(self):
        payload = encode_frame([GaugeRequest("h-01"), GaugeRequest("h-02")])
        self.assertEqual(payload, "G:h-01|G:h-02")

    def test_decode_empty(self):
        self.assertEqual(decode_frame(""), [])

    def test_submit_preserves_order(self):
        session = LinkSession(DictTransport({"a": (34.0, 50.0, 10.0), "b": (33.0, 51.0, 11.0)}))
        got = session.submit([GaugeRequest("b"), GaugeRequest("a")])
        self.assertEqual([r.hive_id for r in got], ["b", "a"])
        self.assertEqual(got[0], Reading("b", 33.0, 51.0, 11.0))

    def test_submit_empty(self):
        session = LinkSession(DictTransport({}))
        self.assertEqual(session.submit([]), [])

    def test_unknown_hive(self):
        session = LinkSession(DictTransport({}))
        with self.assertRaises(UnknownHive):
            session.submit([GaugeRequest("nope")])

    def test_closed_session(self):
        session = LinkSession(DictTransport({}))
        session.close()
        with self.assertRaises(RuntimeError):
            session.submit([GaugeRequest("a")])


if __name__ == "__main__":
    unittest.main()
