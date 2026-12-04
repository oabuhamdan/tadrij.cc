"""The mails of the account feature: email confirmation and password reset (ADR 0016).

Bodies are bilingual, Arabic first, because accounts store no language. Links use
`PUBLIC_BASE_URL` and carry only the signed token. Delivery goes through the contact
feature's `Mailer`; sending after the response keeps the answer's timing the same whether or
not a mail goes out (forgot-password has no email oracle).
"""

import logging
from datetime import datetime
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime, make_msgid

from app.contact.mailer import Mailer, MailUnavailableError
from app.core import clock
from app.core.settings import Settings

logger = logging.getLogger("tadrij.auth")

VERIFY_SUBJECT = "[Tadrij] Confirm your email | أكّد بريدك الإلكتروني في مسار"
RESET_SUBJECT = "[Tadrij] Reset your password | إعادة تعيين كلمة المرور في تدريج"


def verification_link(settings: Settings, token: str) -> str:
    """The page that confirms the address; the token is the only secret in it."""
    return f"{settings.public_base_url}/verify-email?token={token}"


def reset_link(settings: Settings, token: str) -> str:
    """The page where the new password is typed; the token is the only secret in it."""
    return f"{settings.public_base_url}/reset-password?token={token}"


def _message(settings: Settings, to: str, subject: str, body: str, now: datetime) -> EmailMessage:
    """A plain UTF-8 mail on the strict SMTP policy (a CR or LF in a header raises)."""
    message = EmailMessage(policy=SMTP)
    message["To"] = to
    message["From"] = settings.mail_from
    message["Subject"] = subject
    message["Date"] = format_datetime(now)
    message["Message-ID"] = make_msgid(domain=settings.mail_from.rsplit("@", 1)[1])
    message.set_content(body, charset="utf-8")
    return message


def compose_verification(settings: Settings, to: str, token: str) -> EmailMessage:
    """The confirmation mail with its link, valid three days."""
    link = verification_link(settings, token)
    body = (
        "مرحبًا بك في تدريج. أكّد بريدك الإلكتروني بفتح الرابط:\n"
        f"{link}\n"
        "يعمل الرابط ثلاثة أيام. إن لم تنشئ حسابًا فتجاهل هذه الرسالة.\n"
        "\n"
        "Welcome to Tadrij. Confirm your email by opening this link:\n"
        f"{link}\n"
        "The link works for three days. If you did not create an account, ignore this mail.\n"
    )
    return _message(settings, to, VERIFY_SUBJECT, body, clock.now())


def compose_reset(settings: Settings, to: str, token: str) -> EmailMessage:
    """The reset mail with its link, valid one hour and once."""
    link = reset_link(settings, token)
    body = (
        "طلبتَ إعادة تعيين كلمة المرور في تدريج. افتح الرابط لاختيار كلمة مرور جديدة:\n"
        f"{link}\n"
        "يعمل الرابط ساعة واحدة ولمرة واحدة. إن لم تطلب ذلك فتجاهل هذه الرسالة.\n"
        "\n"
        "You asked to reset your Tadrij password. Open this link to choose a new one:\n"
        f"{link}\n"
        "The link works for one hour and once. If you did not ask for this, ignore this mail.\n"
    )
    return _message(settings, to, RESET_SUBJECT, body, clock.now())


def deliver(mailer: Mailer, message: EmailMessage) -> bool:
    """Send `message`; False (with a warning naming only the failure type) when mail is down.

    Never raises and never logs the address or the link.
    """
    try:
        mailer.send(message)
    except MailUnavailableError as exc:
        cause = exc.__cause__
        logger.warning("account mail not delivered: %s", type(cause or exc).__qualname__)
        return False
    return True
