"""Message construction and envelope compilation."""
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
