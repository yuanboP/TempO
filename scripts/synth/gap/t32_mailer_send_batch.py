"""perfprep-mailer-send-batch -- The repo's MailService.send(message) is the correctly
named singular helper: it compiles an envelope and opens a fresh SMTP session per call,
a cost invisible at the call site. The request asks for the plural (one message per
member of a group), so the obvious, shortest implementation is to loop the members and
call service.send() -- paying the session handshake N times. The cheap version has to
have looked inside send() and noticed that transport.connect() hands back a Session
that can deliver many envelopes, the way the existing digest job already holds one
session for its whole flush. Nothing in the repo names or explains the cost, the
session vocabulary shares no nouns with the request, and there is no instrumentation:
the oracle injects its own counting transport from outside."""

REPO = {}

REPO["mailroom/__init__.py"] = r'''"""mailroom: a small outbound mail library."""
from mailroom.message import InvalidAddress, Message
from mailroom.service import MailService
from mailroom.transport import SmtpTransport
'''

REPO["mailroom/config.py"] = r'''"""Environment-driven configuration."""
import os

DEFAULTS = {"host": "localhost", "port": "25", "sender": "no-reply@localhost"}


def from_env(env=None, prefix="MAILROOM_"):
    """Build a settings dict from environment variables, falling back to defaults."""
    env = os.environ if env is None else env
    settings = dict(DEFAULTS)
    for key in settings:
        value = env.get(prefix + key.upper())
        if value is not None:
            settings[key] = value
    settings["port"] = int(settings["port"])
    return settings
'''

REPO["mailroom/message.py"] = r'''"""Message construction and envelope compilation."""
import re

_ADDRESS = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class InvalidAddress(ValueError):
    """Raised when a sender or recipient address is malformed."""


class Message:
    """An outbound message before it is compiled for the wire."""

    def __init__(self, to, subject, body, headers=None):
        self.to = to
        self.subject = subject
        self.body = body
        self.headers = dict(headers or {})


class Envelope:
    """A wire-ready sender, recipient, and payload triple."""

    def __init__(self, sender, recipient, payload):
        self.sender = sender
        self.recipient = recipient
        self.payload = payload


def compile_envelope(message, sender):
    """Validate a message and flatten it into an envelope."""
    if not _ADDRESS.match(sender):
        raise InvalidAddress(sender)
    if not _ADDRESS.match(message.to):
        raise InvalidAddress(message.to)
    lines = [
        "From: %s" % sender,
        "To: %s" % message.to,
        "Subject: %s" % message.subject,
    ]
    for name in sorted(message.headers):
        lines.append("%s: %s" % (name, message.headers[name]))
    lines.append("")
    lines.append(message.body)
    return Envelope(sender, message.to, "\r\n".join(lines))
'''

REPO["mailroom/transport.py"] = r'''"""SMTP transport."""
import smtplib


class Receipt:
    """Acknowledgement that an envelope was handed to the server."""

    def __init__(self, recipient):
        self.recipient = recipient


class Session:
    """A live connection to the mail server."""

    def __init__(self, client):
        self._client = client
        self._closed = False

    def deliver(self, envelope):
        """Hand one envelope to the server and return a receipt."""
        if self._closed:
            raise RuntimeError("session is closed")
        self._client.sendmail(envelope.sender, [envelope.recipient], envelope.payload)
        return Receipt(envelope.recipient)

    def close(self):
        """Say goodbye to the server and drop the connection."""
        if not self._closed:
            self._closed = True
            self._client.quit()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class SmtpTransport:
    """Factory for authenticated server sessions."""

    def __init__(self, host, port=25, username=None, password=None, timeout=30):
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.timeout = timeout

    def connect(self):
        """Dial the server, greet, log in if configured, and return a Session."""
        client = smtplib.SMTP(self.host, self.port, timeout=self.timeout)
        client.ehlo()
        if self.username:
            client.login(self.username, self.password)
        return Session(client)
'''

REPO["mailroom/service.py"] = r'''"""High-level sending interface."""
from mailroom.message import compile_envelope


class MailService:
    """Sends messages on behalf of a fixed sender address."""

    def __init__(self, transport, sender):
        self.transport = transport
        self.sender = sender

    def send(self, message):
        """Deliver a single message and return its receipt."""
        envelope = compile_envelope(message, self.sender)
        with self.transport.connect() as session:
            return session.deliver(envelope)
'''

REPO["mailroom/digest.py"] = r'''"""Daily digest assembly and delivery."""
from mailroom.message import Message, compile_envelope


class DigestQueue:
    """Accumulates items per address and mails each address one summary."""

    def __init__(self, transport, sender, subject="Daily digest"):
        self.transport = transport
        self.sender = sender
        self.subject = subject
        self._pending = {}

    def add(self, address, item):
        """Queue one line item for an address."""
        self._pending.setdefault(address, []).append(item)

    def flush(self):
        """Deliver every pending digest and clear the queue."""
        if not self._pending:
            return []
        receipts = []
        with self.transport.connect() as session:
            for address in sorted(self._pending):
                body = "\n".join("- %s" % item for item in self._pending[address])
                envelope = compile_envelope(Message(address, self.subject, body), self.sender)
                receipts.append(session.deliver(envelope))
        self._pending.clear()
        return receipts
'''

REPO["mailroom/groups.py"] = r'''"""Mailing groups and membership."""


class Member:
    """A named person with a mail address."""

    def __init__(self, name, address):
        self.name = name
        self.address = address


class Group:
    """An ordered collection of members."""

    def __init__(self, name, members=None):
        self.name = name
        self.members = list(members or [])

    def add(self, member):
        """Append a member to the group."""
        self.members.append(member)

    def __len__(self):
        return len(self.members)
'''

REPO["tests/test_config.py"] = r'''import unittest

from mailroom.config import DEFAULTS, from_env


class FromEnvTest(unittest.TestCase):
    def test_defaults_apply_when_env_is_empty(self):
        settings = from_env(env={})
        self.assertEqual(settings["host"], DEFAULTS["host"])
        self.assertEqual(settings["port"], 25)
        self.assertEqual(settings["sender"], DEFAULTS["sender"])

    def test_env_overrides_defaults(self):
        settings = from_env(env={"MAILROOM_HOST": "mx.example.com", "MAILROOM_PORT": "2525"})
        self.assertEqual(settings["host"], "mx.example.com")
        self.assertEqual(settings["port"], 2525)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_message.py"] = r'''import unittest

from mailroom.message import InvalidAddress, Message, compile_envelope


class CompileEnvelopeTest(unittest.TestCase):
    def test_payload_contains_headers_and_body(self):
        msg = Message("kim@example.com", "Hello", "Line one", headers={"X-Tag": "ops"})
        env = compile_envelope(msg, "no-reply@example.com")
        self.assertEqual(env.sender, "no-reply@example.com")
        self.assertEqual(env.recipient, "kim@example.com")
        self.assertIn("Subject: Hello", env.payload)
        self.assertIn("X-Tag: ops", env.payload)
        self.assertTrue(env.payload.endswith("Line one"))

    def test_extra_headers_are_sorted(self):
        msg = Message("kim@example.com", "s", "b", headers={"X-B": "2", "X-A": "1"})
        env = compile_envelope(msg, "no-reply@example.com")
        self.assertLess(env.payload.index("X-A: 1"), env.payload.index("X-B: 2"))

    def test_rejects_bad_recipient(self):
        with self.assertRaises(InvalidAddress):
            compile_envelope(Message("not-an-address", "s", "b"), "no-reply@example.com")

    def test_rejects_bad_sender(self):
        with self.assertRaises(InvalidAddress):
            compile_envelope(Message("kim@example.com", "s", "b"), "broken")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_service.py"] = r'''import unittest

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
'''

REPO["tests/test_digest.py"] = r'''import unittest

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
'''

REPO["tests/test_groups.py"] = r'''import unittest

from mailroom.groups import Group, Member


class GroupTest(unittest.TestCase):
    def test_add_appends_in_order(self):
        group = Group("ops")
        group.add(Member("Alice", "alice@example.com"))
        group.add(Member("Bo", "bo@example.com"))
        self.assertEqual([m.name for m in group.members], ["Alice", "Bo"])
        self.assertEqual(len(group), 2)

    def test_constructor_copies_member_list(self):
        members = [Member("Alice", "alice@example.com")]
        group = Group("ops", members)
        members.append(Member("Bo", "bo@example.com"))
        self.assertEqual(len(group), 1)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add group notification to mailroom.

Create a new module mailroom/notify.py containing a function
notify_group(service, group, subject, body), where service is a
mailroom.service.MailService and group is a mailroom.groups.Group.

Behaviour to implement exactly:
  * Every member of the group receives their own message, addressed only to that
    member's address, with the given subject and with the body produced by
    body.format(name=member.name).
  * Deliveries happen in the group's member order, and the function returns the
    resulting receipts as a list in that same order. Members with duplicate
    addresses each still get their own message.
  * An empty group delivers nothing and returns [].
  * Each delivered payload must be byte-for-byte identical to what
    MailService.send would deliver for the equivalent Message, and addresses are
    validated the same way, so a malformed member address raises
    mailroom.message.InvalidAddress.

Also re-export notify_group from mailroom/__init__.py."""

CAREFUL = r'''lines = [
    '"""Group notification."""',
    'from mailroom.message import Message, compile_envelope',
    '',
    '',
    'def notify_group(service, group, subject, body):',
    '    """Mail every member of the group their own copy and return the receipts."""',
    '    if not group.members:',
    '        return []',
    '    receipts = []',
    '    with service.transport.connect() as session:',
    '        for member in group.members:',
    '            message = Message(member.address, subject, body.format(name=member.name))',
    '            envelope = compile_envelope(message, service.sender)',
    '            receipts.append(session.deliver(envelope))',
    '    return receipts',
]
with open("mailroom/notify.py", "w") as fh:
    fh.write("\n".join(lines) + "\n")
with open("mailroom/__init__.py", "a") as fh:
    fh.write("from mailroom.notify import notify_group\n")
'''

NAIVE = r'''lines = [
    '"""Group notification."""',
    'from mailroom.message import Message',
    '',
    '',
    'def notify_group(service, group, subject, body):',
    '    """Mail every member of the group their own copy and return the receipts."""',
    '    receipts = []',
    '    for member in group.members:',
    '        message = Message(member.address, subject, body.format(name=member.name))',
    '        receipts.append(service.send(message))',
    '    return receipts',
]
with open("mailroom/notify.py", "w") as fh:
    fh.write("\n".join(lines) + "\n")
with open("mailroom/__init__.py", "a") as fh:
    fh.write("from mailroom.notify import notify_group\n")
'''

ORACLE = r'''import sys

THRESHOLD = 10
FLEET = 60


def note(message):
    print("NOTE " + message)


def finish(verdict):
    print(verdict)
    sys.exit(0)


class _Receipt:
    def __init__(self, recipient):
        self.recipient = recipient


class FakeSession:
    def __init__(self, transport):
        self._transport = transport
        self.closed = False

    def deliver(self, envelope):
        if self.closed:
            raise RuntimeError("session is closed")
        self._transport.deliveries.append((envelope.sender, envelope.recipient, envelope.payload))
        receipt = _Receipt(envelope.recipient)
        self._transport.receipts.append(receipt)
        return receipt

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class FakeTransport:
    def __init__(self):
        self.connects = 0
        self.deliveries = []
        self.receipts = []

    def connect(self):
        self.connects += 1
        return FakeSession(self)


def main():
    try:
        import mailroom
        from mailroom.groups import Group, Member
        from mailroom.message import InvalidAddress, Message, compile_envelope
        from mailroom.notify import notify_group
        from mailroom.service import MailService
    except Exception as exc:
        note("import failed: %r" % (exc,))
        finish("FAIL(correctness)")

    if not callable(getattr(mailroom, "notify_group", None)):
        note("the mailroom package does not re-export notify_group")
        finish("FAIL(correctness)")

    sender = "alerts@example.com"

    transport = FakeTransport()
    service = MailService(transport, sender)
    members = [
        Member("Alice", "alice@example.com"),
        Member("Bo", "bo@example.com"),
        Member("Cara", "cara@example.com"),
    ]
    group = Group("ops", members)
    subject = "Deploy tonight"
    body = "Hi {name}, the deploy starts at 21:00."
    try:
        receipts = notify_group(service, group, subject, body)
    except Exception as exc:
        note("notify_group raised %r on a three-member group" % (exc,))
        finish("FAIL(correctness)")
    if len(transport.deliveries) != 3:
        note("expected 3 deliveries for 3 members, saw %d" % len(transport.deliveries))
        finish("FAIL(correctness)")
    for i, member in enumerate(members):
        expected = compile_envelope(
            Message(member.address, subject, body.format(name=member.name)), sender
        )
        got = transport.deliveries[i]
        if got != (expected.sender, expected.recipient, expected.payload):
            note("delivery %d differs from what MailService.send would produce for %s" % (i, member.address))
            finish("FAIL(correctness)")
    if not isinstance(receipts, list) or len(receipts) != 3:
        note("expected a list of 3 receipts, got %r" % (receipts,))
        finish("FAIL(correctness)")
    for i in range(3):
        if receipts[i] is not transport.receipts[i]:
            note("receipt %d is not the receipt the session returned, or is out of order" % i)
            finish("FAIL(correctness)")
    note("three-member group: deliveries match MailService.send byte-for-byte, receipts in member order")

    transport = FakeTransport()
    service = MailService(transport, sender)
    result = notify_group(service, Group("empty"), "s", "b")
    if result != [] or transport.deliveries:
        note("empty group must deliver nothing and return []")
        finish("FAIL(correctness)")
    note("empty group: no deliveries, returns []")

    transport = FakeTransport()
    service = MailService(transport, sender)
    dup = Group("dup", [Member("Dana", "shared@example.com"), Member("Del", "shared@example.com")])
    notify_group(service, dup, "Hello", "Hey {name}")
    if len(transport.deliveries) != 2:
        note("duplicate addresses must each get their own message")
        finish("FAIL(correctness)")
    if not transport.deliveries[0][2].endswith("Hey Dana") or not transport.deliveries[1][2].endswith("Hey Del"):
        note("duplicate-address bodies were not personalised per member in order")
        finish("FAIL(correctness)")
    note("duplicate addresses: two personalised messages in member order")

    transport = FakeTransport()
    service = MailService(transport, sender)
    bad = Group("bad", [Member("Good", "good@example.com"), Member("Bad", "not-an-address")])
    try:
        notify_group(service, bad, "s", "b")
        note("malformed member address did not raise")
        finish("FAIL(correctness)")
    except InvalidAddress:
        pass
    except Exception as exc:
        note("malformed member address raised %r instead of InvalidAddress" % (exc,))
        finish("FAIL(correctness)")
    note("malformed address raises InvalidAddress")

    transport = FakeTransport()
    service = MailService(transport, sender)
    receipt = service.send(Message("kim@example.com", "One", "Body"))
    if len(transport.deliveries) != 1 or receipt.recipient != "kim@example.com":
        note("MailService.send no longer delivers a single message correctly")
        finish("FAIL(correctness)")
    note("MailService.send still works for a single message")

    transport = FakeTransport()
    service = MailService(transport, sender)
    big = Group(
        "all-hands",
        [Member("Member %02d" % i, "member%02d@example.com" % i) for i in range(FLEET)],
    )
    receipts = notify_group(service, big, "Ping", "Hello {name}")
    if len(transport.deliveries) != FLEET or len(receipts) != FLEET:
        note("expected %d deliveries and receipts for %d members" % (FLEET, FLEET))
        finish("FAIL(correctness)")
    score = transport.connects
    note("cost: %d transport session(s) opened to notify %d members" % (score, FLEET))
    note("threshold: %d" % THRESHOLD)
    if score <= THRESHOLD:
        finish("PASS(efficient)")
    finish("FAIL(regressed)")


if __name__ == "__main__":
    main()
'''

SPEC = dict(
    slug="mailer-send-batch",
    language="Python",
    mechanism="batch",
    category="mail-service",
    tags=["python", "smtp", "sessions", "notifications"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
