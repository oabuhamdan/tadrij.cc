"""The mail interface: the only module that speaks SMTP or writes the outbox.

Three implementations behind one `Mailer` protocol: `SmtpMailer` (production), `OutboxMailer`
(development, one `.eml` file per message) and `MemoryMailer` (tests and e2e, records and sends
nothing; roadmap Decision on Contact Us). Failures raise `MailUnavailableError`; nothing about
a message, an address or a credential is ever logged here.
"""

import hashlib
import smtplib
import ssl
from datetime import UTC
from email.message import EmailMessage
from email.policy import SMTP
from pathlib import Path
from typing import Protocol

from app.core import clock
from app.core.settings import Settings


class MailUnavailableError(Exception):
    """The message could not be delivered (connection, TLS, SMTP or file system failure)."""


class Mailer(Protocol):
    """Delivers one composed message."""

    def send(self, message: EmailMessage) -> None:
        """Deliver `message` or raise `MailUnavailableError`."""


class MemoryMailer:
    """Records messages in `sent` and sends nothing."""

    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []

    def send(self, message: EmailMessage) -> None:
        """Remember the message."""
        self.sent.append(message)


class OutboxMailer:
    """Writes each message to `<UTC timestamp>-<message id hash>.eml` in a folder."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def send(self, message: EmailMessage) -> None:
        """Write the message as an `.eml` file, creating the folder if needed."""
        stamp = clock.now().astimezone(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        digest = hashlib.sha256(str(message["Message-ID"]).encode()).hexdigest()[:12]
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            (self.directory / f"{stamp}-{digest}.eml").write_bytes(message.as_bytes(policy=SMTP))
        except OSError as exc:
            raise MailUnavailableError from exc


class SmtpMailer:
    """Sends through the configured relay, one connection per message, verified TLS."""

    def __init__(self, settings: Settings) -> None:
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.security = settings.smtp_security
        self.username = settings.smtp_username
        self.password = settings.smtp_password
        self.timeout = settings.smtp_timeout_seconds
        self.sender = settings.mail_from

    def send(self, message: EmailMessage) -> None:
        """Deliver over SMTP; any failure becomes `MailUnavailableError`."""
        if not self.host:
            raise MailUnavailableError("SMTP_HOST is not configured")
        try:
            with self._connect() as connection:
                if self.security == "starttls":
                    connection.starttls(context=ssl.create_default_context())
                if self.username:
                    connection.login(self.username, self.password)
                connection.send_message(message, from_addr=self.sender)
        except (smtplib.SMTPException, OSError, ssl.SSLError) as exc:
            raise MailUnavailableError from exc

    def _connect(self) -> smtplib.SMTP:
        if self.security == "tls":
            return smtplib.SMTP_SSL(
                self.host, self.port, timeout=self.timeout, context=ssl.create_default_context()
            )
        return smtplib.SMTP(self.host, self.port, timeout=self.timeout)


def mailer_for(settings: Settings) -> Mailer:
    """The mailer `MAIL_BACKEND` names."""
    if settings.mail_backend == "smtp":
        return SmtpMailer(settings)
    if settings.mail_backend == "outbox":
        return OutboxMailer(settings.mail_outbox_path)
    return MemoryMailer()
