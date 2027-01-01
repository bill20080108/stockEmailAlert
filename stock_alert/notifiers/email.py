import os
import smtplib
import ssl
from email.message import EmailMessage


class EmailNotifier:
    def send(self, subject: str, body: str) -> None:
        required = ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "EMAIL_TO")
        values = {key: os.getenv(key, "").strip() for key in required}
        missing = [key for key, value in values.items() if not value]
        if missing:
            raise ValueError("Missing email settings: " + ", ".join(missing))
        port = int(os.getenv("SMTP_PORT", "465"))
        mode = os.getenv("SMTP_SECURITY", "ssl").lower()
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = values["SMTP_USERNAME"]
        message["To"] = values["EMAIL_TO"]
        message.set_content(body)
        context = ssl.create_default_context()
        if mode == "ssl":
            connection = smtplib.SMTP_SSL(values["SMTP_HOST"], port, timeout=30, context=context)
        elif mode == "starttls":
            connection = smtplib.SMTP(values["SMTP_HOST"], port, timeout=30)
        else:
            raise ValueError("SMTP_SECURITY must be ssl or starttls")
        with connection as smtp:
            if mode == "starttls":
                smtp.starttls(context=context)
            smtp.login(values["SMTP_USERNAME"], values["SMTP_PASSWORD"])
            smtp.send_message(message)
