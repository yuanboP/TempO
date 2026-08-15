"""Daily digest assembly and delivery."""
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
