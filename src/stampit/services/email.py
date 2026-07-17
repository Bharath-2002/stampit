"""Pluggable transactional email. Gmail SMTP for real sends; log backend for dev.

Swapping to Resend/SES later means adding one EmailSender implementation and
changing EMAIL_BACKEND — nothing upstream changes.
"""

import asyncio
import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from stampit.services.config import Settings

logger = logging.getLogger("stampit.email")


class EmailSender(Protocol):
    async def send(
        self, *, to: str, subject: str, html: str, text: str | None = None
    ) -> None: ...


class LogEmailSender:
    """Writes emails to the log instead of sending. Default in dev."""

    async def send(
        self, *, to: str, subject: str, html: str, text: str | None = None
    ) -> None:
        logger.info("EMAIL (not sent) to=%s subject=%s\n%s", to, subject, text or html)


class SmtpEmailSender:
    """Sends via SMTP (Gmail with an app password). Runs the blocking smtplib
    call in a worker thread so it never blocks the event loop."""

    def __init__(self, settings: Settings):
        self._s = settings

    async def send(
        self, *, to: str, subject: str, html: str, text: str | None = None
    ) -> None:
        await asyncio.to_thread(self._send_sync, to, subject, html, text)

    def _send_sync(self, to: str, subject: str, html: str, text: str | None) -> None:
        msg = EmailMessage()
        msg["From"] = self._s.email_from
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(text or "This message requires an HTML-capable client.")
        msg.add_alternative(html, subtype="html")
        with smtplib.SMTP(self._s.smtp_host, self._s.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(self._s.smtp_user, self._s.smtp_password)
            smtp.send_message(msg)


def build_email_sender(settings: Settings) -> EmailSender:
    if settings.email_backend == "smtp":
        return SmtpEmailSender(settings)
    return LogEmailSender()
