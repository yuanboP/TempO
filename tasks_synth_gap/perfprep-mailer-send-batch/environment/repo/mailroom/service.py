"""High-level sending interface."""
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
