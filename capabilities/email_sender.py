import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import get_secret


def send_email(to: str, subject: str, body: str) -> str:
    """Send an email using Gmail SMTP."""
    try:
        sender = get_secret("EMAIL_ADDRESS")
        password = get_secret("EMAIL_APP_PASSWORD")

        if not sender or not password:
            return "Email credentials not found in .env file."

        # Create email
        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = to
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        # Send via Gmail SMTP
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.sendmail(sender, to, msg.as_string())

        return f"Email sent successfully to {to}!"

    except Exception as e:
        return f"Failed to send email: {str(e)}"