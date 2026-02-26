import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List


class Mailer:
    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.mailgun.org")
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = os.getenv("SMTP_USER")
        self.smtp_pass = os.getenv("SMTP_PASS")
        self.from_address = os.getenv("FROM_ADDRESS")

    def send_email(self, to_addresses: List[str], subject: str, html_content: str):
        if not self.smtp_user or not self.smtp_pass:
            print("SMTP credentials not configured. Email not sent.")
            return

        msg = MIMEMultipart()
        msg["From"] = self.from_address
        msg["To"] = ", ".join(to_addresses)
        msg["Subject"] = subject

        msg.attach(MIMEText(html_content, "html"))

        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_pass)
                server.send_message(msg)
            print(f"Email sent to {to_addresses}")
        except Exception as e:
            print(f"Failed to send email: {e}")


mailer = Mailer()
