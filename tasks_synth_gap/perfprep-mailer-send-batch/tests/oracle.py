import sys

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
