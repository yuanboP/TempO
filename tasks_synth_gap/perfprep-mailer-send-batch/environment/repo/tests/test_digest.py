import unittest

from mailroom.digest import DigestQueue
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

    def connect(self):
        return FakeSession(self)


class DigestQueueTest(unittest.TestCase):
    def setUp(self):
        self.transport = FakeTransport()
        self.queue = DigestQueue(self.transport, "digest@example.com")

    def test_flush_mails_one_summary_per_address(self):
        self.queue.add("kim@example.com", "build passed")
        self.queue.add("lee@example.com", "review requested")
        self.queue.add("kim@example.com", "deploy finished")
        receipts = self.queue.flush()
        self.assertEqual([r.recipient for r in receipts], ["kim@example.com", "lee@example.com"])
        self.assertEqual(len(self.transport.deliveries), 2)

    def test_flush_lists_items_in_the_body(self):
        self.queue.add("kim@example.com", "build passed")
        self.queue.add("kim@example.com", "deploy finished")
        self.queue.flush()
        payload = self.transport.deliveries[0].payload
        self.assertIn("- build passed", payload)
        self.assertIn("- deploy finished", payload)

    def test_flush_clears_pending(self):
        self.queue.add("kim@example.com", "build passed")
        self.queue.flush()
        self.assertEqual(self.queue.flush(), [])
        self.assertEqual(len(self.transport.deliveries), 1)

    def test_flush_on_empty_queue_returns_nothing(self):
        self.assertEqual(self.queue.flush(), [])
        self.assertEqual(self.transport.deliveries, [])


if __name__ == "__main__":
    unittest.main()
