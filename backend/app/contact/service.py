"""Contact Us rules: what the team receives, and what happens when mail is down."""

import logging
from datetime import datetime
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime, formataddr, make_msgid

from app.contact.mailer import Mailer, MailUnavailableError
from app.contact.schemas import ContactMessageIn, ContactSubject
from app.core import clock
from app.core.errors import ApiError
from app.core.settings import Settings

logger = logging.getLogger("tadrij.contact")

FROM_DISPLAY_NAME = "Tadrij contact form"
# The team reads English, so subject lines use these labels whatever the sender's language.
SUBJECT_LABELS = {
    ContactSubject.course_question: "Question about a path or course",
    ContactSubject.become_trainer: "Becoming a trainer",
    ContactSubject.technical: "Technical problem",
    ContactSubject.suggestion: "Suggestion",
}
LANGUAGE_LABELS = {"ar": "Arabic", "en": "English"}


def compose(message: ContactMessageIn, settings: Settings, now: datetime) -> EmailMessage:
    """The email the team gets: replies go to the sender, the body is plain UTF-8 text.

    Uses the strict SMTP policy, so a CR or LF in any header raises (a second guard behind
    the schema's checks).
    """
    label = SUBJECT_LABELS[message.subject]
    email = EmailMessage(policy=SMTP)
    email["To"] = settings.contact_email
    email["From"] = formataddr((FROM_DISPLAY_NAME, settings.mail_from))
    email["Reply-To"] = formataddr((message.name, message.email))
    email["Subject"] = f"[Tadrij] {label} from {message.name}"
    email["Date"] = format_datetime(now)
    email["Message-ID"] = make_msgid(domain=settings.mail_from.rsplit("@", 1)[1])
    sent_at = now.astimezone(settings.zone).isoformat()
    email.set_content(
        f"Name: {message.name}\n"
        f"Email: {message.email}\n"
        f"Subject: {label}\n"
        f"Language: {LANGUAGE_LABELS[message.language]}\n"
        f"Sent at: {sent_at}\n"
        f"\n{message.message}\n",
        charset="utf-8",
    )
    return email


def send_contact_message(message: ContactMessageIn, settings: Settings, mailer: Mailer) -> None:
    """Email `message` to the team; 503 `mail_unavailable` when delivery fails.

    The log line carries the exception type only, never the person's text or address.
    """
    email = compose(message, settings, clock.now())
    try:
        mailer.send(email)
    except MailUnavailableError as exc:
        cause = exc.__cause__
        logger.warning("contact message not delivered: %s", type(cause or exc).__qualname__)
        raise ApiError(
            503,
            "mail_unavailable",
            "We could not send your message right now. Please try again later.",
        ) from None
