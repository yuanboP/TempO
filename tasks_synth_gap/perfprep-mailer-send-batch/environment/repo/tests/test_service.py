import unittest

from mailroom.message import InvalidAddress, Message
from mailroom.service import MailService
from mailroom.transport import Receipt


class FakeSession:
    def __init__(self, transport):
        self._transport = transport
        self.closed = False

    def deliver(self, envelope):
        if self.closed:
            raise RuntimeError("session is closed")
        self._transport.deliveries.append(envelope)
        return Receipt(envelope.recipient)

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class FakeTransport:
    def __init__(self):
        self.deliveries = []
        self.sessions = []

    def connect(self):
        session = FakeSession(self)
        self.sessions.append(session)
        return session


class MailServiceTest(unittest.TestCase):
    def setUp(self):
        self.transport = FakeTransport()
        self.service = MailService(self.transport, "alerts@example.com")

    def test_send_delivers_and_returns_receipt(self):
        receipt = self.service.send(Message("kim@example.com", "Hi", "Body"))
        self.assertEqual(receipt.recipient, "kim@example.com")
        self.assertEqual(len(self.transport.deliveries), 1)
        envelope = self.transport.deliveries[0]
        self.assertEqual(envelope.sender, "alerts@example.com")
        self.assertIn("Subject: Hi", envelope.payload)

    def test_send_closes_its_session(self):
        self.service.send(Message("kim@example.com", "Hi", "Body"))
        self.assertTrue(self.transport.sessions[-1].closed)

    def test_send_rejects_bad_address(self):
        with self.assertRaises(InvalidAddress):
            self.service.send(Message("nope", "Hi", "Body"))
        self.assertEqual(self.transport.deliveries, [])


if __name__ == "__main__":
    unittest.main()
