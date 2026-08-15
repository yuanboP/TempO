"""SMTP transport."""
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
