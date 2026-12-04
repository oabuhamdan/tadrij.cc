"""The email an invited trainer receives (spec feature 3 `trainer-invitations`)."""

from datetime import datetime
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime, make_msgid

from app.core import clock
from app.core.settings import Settings

SUBJECT = "[Tadrij] You are invited to teach on Tadrij | دعوة للتدريس في مسار"


def invitation_link(settings: Settings, token: str) -> str:
    """The page where the invitee accepts; the token is the only secret in it."""
    return f"{settings.public_base_url}/invite/{token}"


def compose(
    settings: Settings, invitee_email: str, token: str, expires_at: datetime
) -> EmailMessage:
    """The plain UTF-8 mail with the link and expiry date (Amman time) in English and Arabic.

    Uses the strict SMTP policy, so a CR or LF in a header raises (a second guard behind the
    email validation).
    """
    link = invitation_link(settings, token)
    expiry = expires_at.astimezone(settings.zone).strftime("%Y-%m-%d")
    message = EmailMessage(policy=SMTP)
    message["To"] = invitee_email
    message["From"] = settings.mail_from
    message["Subject"] = SUBJECT
    message["Date"] = format_datetime(clock.now())
    message["Message-ID"] = make_msgid(domain=settings.mail_from.rsplit("@", 1)[1])
    message.set_content(
        "You have been invited to become a trainer on Tadrij.\n"
        "Sign in or sign up with this email address, then open the link and press Accept:\n"
        f"{link}\n"
        f"The link works once and expires on {expiry}.\n"
        "\n"
        "تمت دعوتك لتصبح مدرّبًا في تدريج.\n"
        "سجّل الدخول أو أنشئ حسابًا بهذا البريد، ثم افتح الرابط واضغط «قبول»:\n"
        f"{link}\n"
        f"يعمل الرابط مرة واحدة وينتهي في {expiry}.\n",
        charset="utf-8",
    )
    return message
