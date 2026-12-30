import asyncio
import os
import smtplib
from email.message import EmailMessage


class SmtpMailer:
    async def send(self, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = "shop@example.com", to, subject
        message.set_content(body)
        await asyncio.to_thread(self._send, message)

    def _send(self, message: EmailMessage) -> None:
        with smtplib.SMTP(os.environ["SMTP_HOST"], timeout=10) as server:
            server.send_message(message)
