"""mailroom: a small outbound mail library."""
from mailroom.message import InvalidAddress, Message
from mailroom.service import MailService
from mailroom.transport import SmtpTransport
